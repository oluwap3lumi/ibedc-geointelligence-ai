"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  Info,
  ShieldCheck,
} from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { useFilters } from "@/components/filters/filter-provider";
import { EmptyState, ErrorState, LoadingState } from "@/components/states/view-states";
import type { components } from "@/lib/api-types";
import { filterQuery } from "@/lib/filters";
import { formatNumber } from "@/lib/formatters";

type Summary = components["schemas"]["DataQualitySummary"];
type IssuePage = components["schemas"]["DataQualityIssuePage"];
type Severity = "info" | "warning" | "error";

export function DataQualityWorkspace() {
  const { filters } = useFilters();
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const [page, setPage] = useState(1);
  const [rule, setRule] = useState("");
  const [severity, setSeverity] = useState<Severity | "">("");
  const baseQuery = filterQuery(filters);
  const summary = useQuery<Summary>({
    queryKey: ["data-quality-summary", filters],
    queryFn: async () => {
      const response = await fetch(
        `${apiBase}/data-quality/summary${baseQuery ? `?${baseQuery}` : ""}`,
        { credentials: "include" },
      );
      if (!response.ok) throw new Error("Summary unavailable");
      return response.json() as Promise<Summary>;
    },
    enabled: Boolean(apiBase),
  });
  const issues = useQuery<IssuePage | null>({
    queryKey: ["data-quality-issues", filters, page, rule, severity],
    queryFn: async () => {
      const params = new URLSearchParams(baseQuery);
      params.set("page", String(page));
      params.set("page_size", "50");
      if (rule) params.set("rule_id", rule);
      if (severity) params.set("severity", severity);
      const response = await fetch(`${apiBase}/data-quality/issues?${params}`, {
        credentials: "include",
      });
      if (response.status === 403) return null;
      if (!response.ok) throw new Error("Issues unavailable");
      return response.json() as Promise<IssuePage>;
    },
    placeholderData: keepPreviousData,
    enabled: Boolean(apiBase),
  });
  if (!apiBase) return <ErrorState onRetry={() => window.location.reload()} />;
  if (summary.isPending || issues.isPending)
    return <LoadingState label="Loading data-quality evidence" />;
  if (summary.isError || issues.isError)
    return (
      <ErrorState
        onRetry={() => {
          void summary.refetch();
          void issues.refetch();
        }}
      />
    );
  const totals = summary.data.rules.reduce(
    (result, item) => ({
      ...result,
      [item.severity]: (result[item.severity as Severity] ?? 0) + item.count,
    }),
    { info: 0, warning: 0, error: 0 } as Record<Severity, number>,
  );
  const severityCards = [
    { key: "error" as const, label: "Errors", icon: CircleAlert },
    { key: "warning" as const, label: "Warnings", icon: AlertTriangle },
    { key: "info" as const, label: "Information", icon: Info },
  ];
  return (
    <div className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-3">
        {severityCards.map(({ key, label, icon: Icon }) => (
          <button
            key={key}
            type="button"
            onClick={() => {
              setSeverity(severity === key ? "" : key);
              setPage(1);
            }}
            className={`panel-surface rounded-2xl border p-5 text-left ${severity === key ? "border-primary" : "border-border"}`}
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="technical-label text-muted-foreground">{label}</p>
                <p className="mt-3 font-heading text-4xl font-semibold">
                  {formatNumber(totals[key])}
                </p>
              </div>
              <Icon aria-hidden="true" className="size-5 text-primary" />
            </div>
            <p className="mt-2 text-xs text-muted-foreground">
              Issue occurrences in the active filtered scope.
            </p>
          </button>
        ))}
      </div>
      <section className="panel-surface rounded-2xl border border-border p-4">
        <div className="mb-3 flex items-center gap-2">
          <ShieldCheck className="size-4 text-primary" />
          <h2 className="font-heading text-lg font-semibold uppercase">Named checks</h2>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => {
              setRule("");
              setPage(1);
            }}
            className={`rounded-full border px-3 py-1.5 text-xs ${!rule ? "border-primary bg-primary/10 text-primary" : "border-border"}`}
          >
            All rules
          </button>
          {summary.data.rules.map((item) => (
            <button
              key={`${item.rule_id}-${item.severity}`}
              type="button"
              onClick={() => {
                setRule(item.rule_id);
                setPage(1);
              }}
              className={`rounded-full border px-3 py-1.5 text-xs ${rule === item.rule_id ? "border-primary bg-primary/10 text-primary" : "border-border"}`}
            >
              {item.rule_id.replaceAll("_", " ")} · {formatNumber(item.count)}
            </button>
          ))}
        </div>
      </section>
      <section className="panel-surface overflow-hidden rounded-2xl border border-border">
        <div className="border-b border-border p-4">
          <h2 className="font-heading text-xl font-semibold uppercase">Issue drill-down</h2>
          <p className="mt-1 text-xs text-muted-foreground">
            Normalized context only. Open the exact register row for full governed detail.
          </p>
        </div>
        {issues.data === null ? (
          <p className="p-5 text-sm text-muted-foreground">Issue details require analyst access.</p>
        ) : issues.data.rows.length === 0 ? (
          <div className="p-5">
            <EmptyState
              title="No matching issues"
              description="No validation issues match the active scope and rule selections."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="bg-muted/35 text-xs uppercase">
                <tr>
                  <th className="p-3">Severity</th>
                  <th className="p-3">Rule</th>
                  <th className="p-3">Asset</th>
                  <th className="p-3">State / Region</th>
                  <th className="p-3">Field</th>
                  <th className="p-3">Evidence</th>
                </tr>
              </thead>
              <tbody>
                {issues.data.rows.map((issue) => {
                  const params = new URLSearchParams(baseQuery);
                  params.set("row", String(issue.row_id));
                  return (
                    <tr key={issue.id} className="border-t border-border/60">
                      <td className="p-3 font-semibold uppercase">{issue.severity}</td>
                      <td className="p-3">{issue.rule_id}</td>
                      <td className="p-3">
                        <Link
                          href={`/assets?${params}`}
                          className="font-semibold text-primary hover:underline"
                        >
                          {issue.asset_id ?? `Source row ${issue.source_row}`}
                        </Link>
                        <span className="block text-xs text-muted-foreground">
                          {issue.dss_name ?? "Unnamed DSS"}
                        </span>
                      </td>
                      <td className="p-3">
                        {issue.state ?? "—"} / {issue.region ?? "—"}
                      </td>
                      <td className="p-3">{issue.field_name ?? "—"}</td>
                      <td className="max-w-sm p-3 text-muted-foreground">{issue.detail}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        {issues.data && (
          <div className="flex items-center justify-between border-t border-border p-4 text-sm">
            <p>
              {formatNumber(issues.data.total)} issues · Page {page}
            </p>
            <div className="flex gap-2">
              <button
                aria-label="Previous issue page"
                disabled={page === 1}
                onClick={() => setPage((value) => value - 1)}
                className="grid size-8 place-items-center rounded border border-input disabled:opacity-40"
              >
                <ChevronLeft className="size-4" />
              </button>
              <button
                aria-label="Next issue page"
                disabled={page * 50 >= issues.data.total}
                onClick={() => setPage((value) => value + 1)}
                className="grid size-8 place-items-center rounded border border-input disabled:opacity-40"
              >
                <ChevronRight className="size-4" />
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
