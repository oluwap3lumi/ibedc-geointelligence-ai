"use client";

import { useQuery } from "@tanstack/react-query";
import { CircleHelp, Gauge, RadioTower, ShieldAlert, Zap } from "lucide-react";
import { EChart } from "@/components/charts/echart";
import { useFilters } from "@/components/filters/filter-provider";
import { EmptyState, ErrorState, LoadingState } from "@/components/states/view-states";
import type { components } from "@/lib/api-types";
import { distributionOption, meteringComparisonOption, ratingOption } from "@/lib/chart-options";
import { filterQuery } from "@/lib/filters";
import { formatNumber, formatPercent } from "@/lib/formatters";

type Kpis = components["schemas"]["KpiSnapshot"];
type Breakdowns = components["schemas"]["DashboardBreakdowns"];

function MetricCard({
  label,
  value,
  note,
  icon: Icon,
  coverage,
}: {
  label: string;
  value: string;
  note: string;
  icon: typeof Gauge;
  coverage?: components["schemas"]["Coverage"];
}) {
  return (
    <article className="panel-surface rounded-2xl border border-border p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="technical-label text-muted-foreground">{label}</p>
          <p className="mt-3 font-heading text-4xl font-semibold">{value}</p>
        </div>
        <span className="grid size-10 place-items-center rounded-xl bg-primary/10 text-primary">
          <Icon aria-hidden="true" className="size-5" />
        </span>
      </div>
      <p className="mt-2 text-xs leading-5 text-muted-foreground">{note}</p>
      {coverage && (
        <p className="mt-4 text-[0.68rem] font-semibold text-muted-foreground">
          {formatPercent(coverage.percent / 100)} coverage · {formatNumber(coverage.used)} of{" "}
          {formatNumber(coverage.eligible)}
        </p>
      )}
    </article>
  );
}
function Panel({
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

export function MeteringAnalytics() {
  const { filters, setFilter } = useFilters();
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const queryString = filterQuery(filters);
  const analytics = useQuery<{ kpis: Kpis; breakdowns: Breakdowns }>({
    queryKey: ["metering-analytics", filters],
    queryFn: async () => {
      const suffix = queryString ? `?${queryString}` : "";
      const [a, b] = await Promise.all([
        fetch(`${apiBase}/kpis${suffix}`, { credentials: "include" }),
        fetch(`${apiBase}/dashboard/breakdowns${suffix}`, { credentials: "include" }),
      ]);
      if (!a.ok || !b.ok) throw new Error("Metering analytics unavailable");
      return { kpis: (await a.json()) as Kpis, breakdowns: (await b.json()) as Breakdowns };
    },
    enabled: Boolean(apiBase),
  });
  if (!apiBase) return <ErrorState onRetry={() => window.location.reload()} />;
  if (analytics.isPending) return <LoadingState label="Loading metering analytics" />;
  if (analytics.isError) return <ErrorState onRetry={() => void analytics.refetch()} />;
  const { kpis, breakdowns } = analytics.data;
  if (kpis.total_dss_records === 0)
    return (
      <EmptyState
        title="No infrastructure records in scope"
        description="No V1 DSS records match the active filters. Clear or adjust the filters to continue."
      />
    );
  const metering = {
    metered: kpis.feeder_pillar_metering.counts.metered ?? 0,
    unmetered: kpis.feeder_pillar_metering.counts.unmetered ?? 0,
    unknown: kpis.feeder_pillar_metering.counts.unknown ?? 0,
  };
  const voltage = {
    "11 kV": kpis.voltage_level.counts["11_kv"] ?? 0,
    "33 kV": kpis.voltage_level.counts["33_kv"] ?? 0,
    unknown: kpis.voltage_level.counts.unknown ?? 0,
  };
  return (
    <div className="space-y-4">
      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          label="Feeder pillars metered"
          value={formatNumber(metering.metered)}
          note="Recorded feeder-pillar meter installation—not customer metering."
          icon={RadioTower}
          coverage={kpis.feeder_pillar_metering.coverage}
        />
        <MetricCard
          label="Feeder pillars unmetered"
          value={formatNumber(metering.unmetered)}
          note="Classified UNMETERED or NOT METERED in the source."
          icon={ShieldAlert}
          coverage={kpis.feeder_pillar_metering.coverage}
        />
        <MetricCard
          label="Metering unknown"
          value={formatNumber(metering.unknown)}
          note="Unknown remains separate and is never inferred as metered."
          icon={CircleHelp}
        />
        <MetricCard
          label="Recorded rating total"
          value={String(kpis.recorded_transformer_rating.total)}
          note="Probable MVA—unit unconfirmed; no conversion or extrapolation."
          icon={Zap}
          coverage={kpis.recorded_transformer_rating.coverage}
        />
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <Panel title="Feeder pillar metering" note={kpis.feeder_pillar_metering.coverage.note}>
          <EChart
            option={distributionOption(metering, "Feeder pillar metering")}
            label="Feeder pillar metering distribution including unknown"
            onSelect={(name) => setFilter("feeder_pillar_metering", name)}
          />
        </Panel>
        <Panel title="High-side voltage" note={kpis.voltage_level.coverage.note}>
          <EChart
            option={distributionOption(voltage, "High-side voltage")}
            label="High-side voltage distribution including unknown"
          />
        </Panel>
        <Panel
          title="Metering by State"
          note="State is an independent geographic comparison, not Region’s parent."
        >
          <EChart
            option={meteringComparisonOption(breakdowns.states)}
            label="Feeder pillar metering comparison by state"
          />
        </Panel>
        <Panel
          title="Metering by Region"
          note="Metered, unmetered, and unknown under the active operational scope."
        >
          <EChart
            option={meteringComparisonOption(breakdowns.regions)}
            label="Feeder pillar metering comparison by region"
          />
        </Panel>
        <Panel title="Exact recorded ratings" note={breakdowns.rating_coverage.note}>
          <EChart
            option={ratingOption(breakdowns.exact_ratings)}
            label="Exact recorded transformer rating distribution"
          />
        </Panel>
        <Panel title="Guardrails" note="Deliberate exclusions protect executive interpretation.">
          <ul className="space-y-3 pt-3 text-sm text-muted-foreground">
            <li>Transformer loading is excluded because usable coverage is approximately 1%.</li>
            <li>Owner/site label is not treated as ownership and has no ownership KPI.</li>
            <li>
              Manufacture and installation years are not yet modeled as cleaned analytical fields.
            </li>
            <li>Rating units remain unconfirmed; no kVA conversion is performed.</li>
          </ul>
        </Panel>
      </div>
    </div>
  );
}
