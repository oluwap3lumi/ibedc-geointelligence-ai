"use client";

import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { FilterBar } from "@/components/filters/filter-bar";
import { useFilters } from "@/components/filters/filter-provider";
import { Button } from "@/components/ui/button";
import type { components } from "@/lib/api-types";
import { copilotDownloadHref } from "@/lib/copilot-actions";
import { filterKeys } from "@/lib/filters";
import {
  clearReportMapAttachment,
  getReportMapAttachment,
  subscribeToReportMap,
} from "@/lib/report-map-attachment";

type ReportRequest = components["schemas"]["StandaloneReportRequest"];
type ReportResult = components["schemas"]["ToolEnvelope"];

export function ReportWorkspace() {
  const { filters } = useFilters();
  const [format, setFormat] = useState<ReportRequest["format"]>("pdf");
  const [template, setTemplate] = useState<ReportRequest["template"]>("summary");
  const [aggregate, setAggregate] = useState<ReportRequest["aggregate"]>("count");
  const [groupBy, setGroupBy] = useState<ReportRequest["group_by"]>("state");
  const [result, setResult] = useState<ReportResult>();
  const [error, setError] = useState<string>();
  const [pending, setPending] = useState(false);
  const mapAttachment = useSyncExternalStore(
    subscribeToReportMap,
    getReportMapAttachment,
    () => null,
  );
  const active = useRef<AbortController | null>(null);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const download = result && apiBase ? copilotDownloadHref(result.ui?.export, apiBase) : null;
  const fieldStyle = "mt-1 block w-full rounded-md border bg-background p-2";
  const combined = template === "condition_metering";
  const attachMap = Boolean(mapAttachment && (combined || format === "pdf"));

  useEffect(() => () => active.current?.abort(), []);

  async function generate() {
    if (!apiBase || active.current) return;
    const controller = new AbortController();
    active.current = controller;
    setPending(true);
    setResult(undefined);
    setError(undefined);
    const body: ReportRequest = {
      format: combined ? "pdf" : format,
      template: combined ? "condition_metering" : "summary",
      ...(mapAttachment && attachMap ? { map_snapshot: mapAttachment } : {}),
      aggregate: combined ? "count" : aggregate,
      group_by: combined ? null : groupBy || null,
      filters: filterKeys.flatMap((field) => {
        const value = filters[field];
        return value ? [{ field, operator: "eq" as const, values: [value] }] : [];
      }),
    };
    try {
      const response = await fetch(`${apiBase}/copilot/reports`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
        signal: controller.signal,
      });
      if (response.status === 503) throw new Error("Reports are unavailable in this environment.");
      if (response.status === 401) throw new Error("Sign in to generate reports.");
      if (response.status === 403) throw new Error("Generating reports requires analyst access.");
      if (!response.ok)
        throw new Error("Report generation failed. Check your filters and try again.");
      const report = (await response.json()) as ReportResult;
      if (!copilotDownloadHref(report.ui?.export, apiBase)) {
        throw new Error("The report service did not return a download.");
      }
      if (!controller.signal.aborted) {
        setResult(report);
        if (attachMap && getReportMapAttachment() === mapAttachment) clearReportMapAttachment();
      }
    } catch (reason) {
      if (!controller.signal.aborted) {
        setError(reason instanceof Error ? reason.message : "Report generation failed.");
      }
    } finally {
      active.current = null;
      if (!controller.signal.aborted) setPending(false);
    }
  }

  return (
    <div className="space-y-6">
      <FilterBar />
      <section aria-labelledby="report-form-title" className="panel-surface rounded-xl border p-5">
        <h2 id="report-form-title" className="text-2xl font-semibold">
          Create a report
        </h2>
        <form
          className="mt-4 space-y-4"
          onSubmit={(event) => {
            event.preventDefault();
            void generate();
          }}
        >
          <fieldset disabled={pending} className="grid gap-4 sm:grid-cols-3">
            <legend className="sr-only">Report options</legend>
            <label className="sm:col-span-3">
              Report template
              <select
                className={fieldStyle}
                value={template}
                onChange={(event) => setTemplate(event.target.value as ReportRequest["template"])}
              >
                <option value="summary">Filtered DSS summary</option>
                <option value="condition_metering">Condition and feeder pillar metering PDF</option>
              </select>
            </label>
            {combined ? (
              <p className="text-sm text-muted-foreground sm:col-span-3">
                The PDF includes separate condition and metering sections with classification
                coverage.
              </p>
            ) : (
              <>
                <label>
                  Format
                  <select
                    className={fieldStyle}
                    value={format}
                    onChange={(event) => setFormat(event.target.value as ReportRequest["format"])}
                  >
                    <option value="pdf">Executive PDF</option>
                    <option value="xlsx">Excel workbook</option>
                  </select>
                </label>
                <label>
                  Measure
                  <select
                    className={fieldStyle}
                    value={aggregate}
                    onChange={(event) =>
                      setAggregate(event.target.value as ReportRequest["aggregate"])
                    }
                  >
                    <option value="count">DSS record count</option>
                    <option value="sum_recorded_rating">
                      Recorded rating sum (unit unconfirmed)
                    </option>
                  </select>
                </label>
                <label>
                  Group by
                  <select
                    className={fieldStyle}
                    value={groupBy ?? ""}
                    onChange={(event) =>
                      setGroupBy((event.target.value || null) as ReportRequest["group_by"])
                    }
                  >
                    <option value="">No grouping</option>
                    <option value="state">State</option>
                    <option value="region">Region</option>
                    <option value="condition">Equipment condition</option>
                    <option value="feeder_pillar_metering">Feeder pillar metering</option>
                    <option value="status">Operating status</option>
                    <option value="voltage_level">High-side voltage</option>
                  </select>
                </label>
              </>
            )}
          </fieldset>
          {mapAttachment ? (
            <div className="flex flex-wrap items-center gap-3 rounded-md border p-3 text-sm">
              <p>
                {attachMap
                  ? "Map snapshot attached to this PDF."
                  : "Map snapshot reserved for PDF."}
                {mapAttachment.includes_demo ? " DEMO DATA is included in the image." : ""}
              </p>
              <Button
                type="button"
                variant="outline"
                disabled={pending}
                onClick={clearReportMapAttachment}
              >
                Remove snapshot
              </Button>
            </div>
          ) : null}
          <Button type="submit" disabled={!apiBase || pending}>
            {pending ? "Generating report…" : "Generate report"}
          </Button>
          {!apiBase ? (
            <p className="text-sm text-muted-foreground">Reports API is not configured.</p>
          ) : null}
          {error ? (
            <p role="alert" className="text-sm">
              {error}
            </p>
          ) : null}
        </form>
      </section>
      {result && download ? (
        <section aria-labelledby="report-ready-title" className="rounded-xl border bg-card p-5">
          <h2 id="report-ready-title" className="text-xl font-semibold">
            Report ready
          </h2>
          <p role="status">{result.summary}</p>
          <p className="mt-2 text-sm">{result.evidence.query_spec}</p>
          <p className="text-sm">{result.evidence.coverage.note}</p>
          {result.warnings?.map((warning) => (
            <p className="text-sm" key={warning}>
              {warning}
            </p>
          ))}
          <a
            className="mt-3 inline-block text-primary underline"
            href={download}
            referrerPolicy="no-referrer"
          >
            Download report
          </a>
          <p className="mt-1 text-sm text-muted-foreground">
            This link expires five minutes after generation.
          </p>
        </section>
      ) : null}
    </div>
  );
}
