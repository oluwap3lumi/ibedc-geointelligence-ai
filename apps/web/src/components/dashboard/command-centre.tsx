"use client";

import { Activity, Database, Gauge, RadioTower, Zap } from "lucide-react";
import { useReducedMotion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";
import { EChart } from "@/components/charts/echart";
import { useFilters } from "@/components/filters/filter-provider";
import { EmptyState, ErrorState, LoadingState } from "@/components/states/view-states";
import type { components } from "@/lib/api-types";
import {
  comparisonOption,
  distributionOption,
  feederOption,
  ratingOption,
} from "@/lib/chart-options";
import { filterQuery } from "@/lib/filters";
import { formatNumber, formatPercent } from "@/lib/formatters";

type Kpis = components["schemas"]["KpiSnapshot"];
type Breakdowns = components["schemas"]["DashboardBreakdowns"];
interface DashboardData {
  kpis: Kpis;
  breakdowns: Breakdowns;
}

function CoverageBadge({ coverage }: { coverage: components["schemas"]["Coverage"] }) {
  return (
    <span
      title={coverage.note}
      className="rounded-full border border-border bg-muted/60 px-2 py-1 text-[0.65rem] font-semibold text-muted-foreground"
    >
      {formatPercent(coverage.percent / 100)} coverage · {formatNumber(coverage.used)} of{" "}
      {formatNumber(coverage.eligible)}
    </span>
  );
}

function AnimatedCount({ value }: { value: number }) {
  const reduceMotion = useReducedMotion();
  const [display, setDisplay] = useState(0);
  useEffect(() => {
    if (reduceMotion) return;
    const started = performance.now();
    let frame = 0;
    const tick = (now: number) => {
      const progress = Math.min((now - started) / 500, 1);
      setDisplay(Math.round(value * (1 - Math.pow(1 - progress, 3))));
      if (progress < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [reduceMotion, value]);
  return <>{formatNumber(reduceMotion ? value : display)}</>;
}

function KpiCard({
  label,
  value,
  note,
  icon: Icon,
  coverage,
}: {
  label: string;
  value: React.ReactNode;
  note: string;
  icon: typeof Gauge;
  coverage?: components["schemas"]["Coverage"];
}) {
  return (
    <article className="panel-surface rounded-2xl border border-border p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="technical-label text-muted-foreground">{label}</p>
          <p className="mt-3 font-heading text-4xl font-semibold tracking-tight">{value}</p>
        </div>
        <span className="grid size-10 place-items-center rounded-xl bg-primary/10 text-primary">
          <Icon aria-hidden="true" className="size-5" />
        </span>
      </div>
      <p className="mt-2 text-xs leading-5 text-muted-foreground">{note}</p>
      {coverage && (
        <div className="mt-4">
          <CoverageBadge coverage={coverage} />
        </div>
      )}
    </article>
  );
}

function ChartPanel({
  title,
  note,
  children,
}: {
  title: string;
  note: string;
  children: React.ReactNode;
}) {
  return (
    <article className="panel-surface rounded-2xl border border-border p-5">
      <h2 className="font-heading text-xl font-semibold uppercase">{title}</h2>
      <p className="mt-1 text-xs leading-5 text-muted-foreground">{note}</p>
      <div className="mt-3">{children}</div>
    </article>
  );
}

export function CommandCentre() {
  const { filters, setFilter } = useFilters();
  const query = filterQuery(filters);
  const [data, setData] = useState<DashboardData | null>(null);
  const [loadedQuery, setLoadedQuery] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const loading = Boolean(apiBase) && loadedQuery !== query;

  useEffect(() => {
    if (!apiBase) return;
    const controller = new AbortController();
    const suffix = query ? `?${query}` : "";
    Promise.all([
      fetch(`${apiBase}/kpis${suffix}`, { signal: controller.signal, credentials: "include" }),
      fetch(`${apiBase}/dashboard/breakdowns${suffix}`, {
        signal: controller.signal,
        credentials: "include",
      }),
    ])
      .then(async ([kpisResponse, breakdownsResponse]) => {
        if (!kpisResponse.ok || !breakdownsResponse.ok)
          throw new Error("Dashboard service unavailable");
        return {
          kpis: (await kpisResponse.json()) as Kpis,
          breakdowns: (await breakdownsResponse.json()) as Breakdowns,
        };
      })
      .then((nextData) => {
        setData(nextData);
        setError(null);
        setLoadedQuery(query);
      })
      .catch((reason: unknown) => {
        if (reason instanceof DOMException && reason.name === "AbortError") return;
        setError("Dashboard metrics could not be loaded. No values have been estimated.");
        setLoadedQuery(query);
      });
    return () => controller.abort();
  }, [apiBase, query]);

  const options = useMemo(
    () =>
      data
        ? {
            condition: distributionOption(
              {
                good: data.kpis.condition.counts.good ?? 0,
                bad: data.kpis.condition.counts.bad ?? 0,
                unknown: data.kpis.condition.counts.unknown ?? 0,
              },
              "Equipment condition",
            ),
            metering: distributionOption(
              data.kpis.feeder_pillar_metering.counts,
              "Feeder pillar metering",
            ),
            status: distributionOption(
              {
                active: data.kpis.status.counts.active ?? 0,
                inactive: data.kpis.status.counts.inactive ?? 0,
                unknown: data.kpis.status.counts.unknown ?? 0,
              },
              "Operating status",
            ),
            states: comparisonOption(data.breakdowns.states),
            regions: comparisonOption(data.breakdowns.regions),
            feeders: feederOption(data.breakdowns.feeders),
            ratings: ratingOption(data.breakdowns.exact_ratings),
          }
        : null,
    [data],
  );

  if (!apiBase) return <ErrorState onRetry={() => window.location.reload()} />;
  if (loading && !data) return <LoadingState label="Loading documented dashboard metrics" />;
  if (error || !data || !options)
    return (
      <div>
        <ErrorState onRetry={() => window.location.reload()} />
        <p className="mt-3 text-center text-sm text-warning">{error}</p>
      </div>
    );
  const { kpis, breakdowns } = data;
  if (kpis.total_dss_records === 0)
    return (
      <EmptyState
        title="No records in scope"
        description="No V1 DSS records match the active filters. Clear or adjust the filters to continue."
      />
    );
  return (
    <div
      className={loading ? "opacity-60 transition-opacity" : "transition-opacity"}
      aria-busy={loading}
    >
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <KpiCard
          label="DSS records"
          value={<AnimatedCount value={kpis.total_dss_records} />}
          note="Source records in the active V1 scope; duplicate IDs remain counted."
          icon={Database}
        />
        <KpiCard
          label="Active status"
          value={<AnimatedCount value={kpis.status.counts.active ?? 0} />}
          note="Inactive and unknown records remain visible in the status chart."
          icon={Activity}
          coverage={kpis.status.coverage}
        />
        <KpiCard
          label="Feeder pillars metered"
          value={<AnimatedCount value={kpis.feeder_pillar_metering.counts.metered ?? 0} />}
          note="Feeder-pillar installation status—not customer metering."
          icon={RadioTower}
          coverage={kpis.feeder_pillar_metering.coverage}
        />
        <KpiCard
          label="Recorded rating total"
          value={String(kpis.recorded_transformer_rating.total)}
          note="Probable MVA—unit unconfirmed. No conversion or extrapolation."
          icon={Zap}
          coverage={kpis.recorded_transformer_rating.coverage}
        />
      </div>
      <div className="mt-4 grid gap-4 xl:grid-cols-3">
        <ChartPanel title="Equipment condition" note={kpis.condition.coverage.note}>
          <EChart
            option={options.condition}
            label="Equipment condition distribution including unknown"
            onSelect={(name) => setFilter("condition", name)}
          />
        </ChartPanel>
        <ChartPanel title="Operating status" note={kpis.status.coverage.note}>
          <EChart
            option={options.status}
            label="Operating status distribution"
            onSelect={(name) => setFilter("status", name)}
          />
        </ChartPanel>
        <ChartPanel title="Feeder pillar metering" note={kpis.feeder_pillar_metering.coverage.note}>
          <EChart
            option={options.metering}
            label="Feeder pillar metering distribution"
            onSelect={(name) => setFilter("feeder_pillar_metering", name)}
          />
        </ChartPanel>
      </div>
      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        <ChartPanel
          title="State comparison"
          note="State is a separate geographic comparison, not Region’s parent."
        >
          <EChart option={options.states} label="DSS operating status comparison by state" />
        </ChartPanel>
        <ChartPanel
          title="Region comparison"
          note="Operational Region comparison under the current independent filters."
        >
          <EChart option={options.regions} label="DSS operating status comparison by region" />
        </ChartPanel>
        <ChartPanel
          title="Top feeders"
          note="Top ten feeder IDs by DSS record count; unmetered means feeder pillar unmetered."
        >
          <EChart
            option={options.feeders}
            label="Top feeder groups by DSS count and unmetered feeder pillars"
          />
        </ChartPanel>
        <ChartPanel title="Exact recorded ratings" note={breakdowns.rating_coverage.note}>
          <EChart
            option={options.ratings}
            label="Ten most frequent exact recorded transformer ratings"
          />
          <div className="mt-2">
            <CoverageBadge coverage={breakdowns.rating_coverage} />
          </div>
        </ChartPanel>
      </div>
    </div>
  );
}
