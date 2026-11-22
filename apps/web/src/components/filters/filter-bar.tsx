"use client";

import { FilterX, SlidersHorizontal } from "lucide-react";
import type { FilterKey } from "@/lib/filters";
import { useFilters } from "./filter-provider";

interface Choice {
  value: string;
  label: string;
}
function FilterSelect({
  name,
  label,
  value,
  choices,
  disabled = false,
}: {
  name: FilterKey;
  label: string;
  value?: string;
  choices: Choice[];
  disabled?: boolean;
}) {
  const { setFilter } = useFilters();
  return (
    <label className="grid min-w-40 gap-1.5 text-xs font-medium text-muted-foreground">
      <span>{label}</span>
      <select
        aria-label={label}
        value={value ?? ""}
        disabled={disabled}
        onChange={(event) => setFilter(name, event.target.value)}
        className="h-9 rounded-lg border border-input bg-background px-2.5 text-sm text-foreground outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-45"
      >
        <option value="">All</option>
        {choices.map((choice) => (
          <option key={`${choice.value}-${choice.label}`} value={choice.value}>
            {choice.label}
          </option>
        ))}
      </select>
    </label>
  );
}
const textChoices = (items: string[]) =>
  items.map((value) => ({ value, label: value.replaceAll("_", " ") }));

export function FilterBar() {
  const { filters, options, loading, error, clearFilters } = useFilters();
  const activeCount = Object.keys(filters).length;
  return (
    <section
      aria-label="Shared data filters"
      className="panel-surface mb-6 rounded-2xl border border-border p-4"
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <SlidersHorizontal aria-hidden="true" className="size-4 text-primary" />
          <h2 className="font-heading text-lg font-semibold uppercase">Data filters</h2>
          {activeCount > 0 && (
            <span className="rounded-full bg-primary/12 px-2 py-0.5 text-xs font-semibold text-primary">
              {activeCount} active
            </span>
          )}
        </div>
        <button
          type="button"
          onClick={clearFilters}
          disabled={activeCount === 0}
          className="inline-flex h-8 items-center gap-1.5 rounded-lg px-2.5 text-xs text-muted-foreground hover:bg-muted hover:text-foreground disabled:opacity-40"
        >
          <FilterX aria-hidden="true" className="size-3.5" />
          Clear all
        </button>
      </div>
      <div className="grid gap-4 xl:grid-cols-[minmax(10rem,0.65fr)_minmax(0,3fr)]">
        <fieldset className="rounded-xl border border-border/70 p-3">
          <legend className="technical-label px-1 text-muted-foreground">
            Geographic attribute
          </legend>
          <FilterSelect
            name="state"
            label="State"
            value={filters.state}
            choices={textChoices(options.states)}
            disabled={loading}
          />
          <p className="mt-2 text-[0.65rem] leading-4 text-muted-foreground">
            State is a separate geographic filter, not Region’s parent.
          </p>
        </fieldset>
        <fieldset className="rounded-xl border border-border/70 p-3">
          <legend className="technical-label px-1 text-muted-foreground">
            Operational hierarchy
          </legend>
          <div className="flex flex-wrap gap-3">
            <FilterSelect
              name="region"
              label="Region"
              value={filters.region}
              choices={textChoices(options.regions)}
              disabled={loading}
            />
            <FilterSelect
              name="business_hub_id"
              label="Business Hub"
              value={filters.business_hub_id}
              choices={options.business_hubs.map(({ id, name }) => ({
                value: id,
                label: `${name} · ${id}`,
              }))}
              disabled={loading || !filters.region}
            />
            <FilterSelect
              name="feeder_id"
              label="Feeder"
              value={filters.feeder_id}
              choices={options.feeders.map(({ id, name }) => ({
                value: id,
                label: `${name} · ${id}`,
              }))}
              disabled={loading || !filters.business_hub_id}
            />
          </div>
        </fieldset>
      </div>
      <div className="mt-4 flex flex-wrap gap-3 border-t border-border/70 pt-4">
        <FilterSelect
          name="status"
          label="Status"
          value={filters.status}
          choices={textChoices(options.statuses)}
          disabled={loading}
        />
        <FilterSelect
          name="condition"
          label="Condition"
          value={filters.condition}
          choices={textChoices(options.conditions)}
          disabled={loading}
        />
        <FilterSelect
          name="voltage_level"
          label="Voltage level"
          value={filters.voltage_level}
          choices={textChoices(options.voltage_levels)}
          disabled={loading}
        />
        <FilterSelect
          name="feeder_pillar_metering"
          label="Feeder pillar metered"
          value={filters.feeder_pillar_metering}
          choices={textChoices(options.feeder_pillar_metering)}
          disabled={loading}
        />
      </div>
      {loading && (
        <p role="status" className="mt-3 text-xs text-muted-foreground">
          Refreshing available choices…
        </p>
      )}
      {error && (
        <p role="alert" className="mt-3 text-xs text-warning">
          {error}
        </p>
      )}
    </section>
  );
}
