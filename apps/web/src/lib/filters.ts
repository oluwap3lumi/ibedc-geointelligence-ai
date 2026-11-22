export const filterKeys = [
  "state",
  "region",
  "business_hub_id",
  "feeder_id",
  "status",
  "condition",
  "voltage_level",
  "feeder_pillar_metering",
] as const;
export type FilterKey = (typeof filterKeys)[number];
export type FilterState = Partial<Record<FilterKey, string>>;

const descendants: Partial<Record<FilterKey, FilterKey[]>> = {
  state: ["region", "business_hub_id", "feeder_id"],
  region: ["business_hub_id", "feeder_id"],
  business_hub_id: ["feeder_id"],
};

export function readFilters(params: URLSearchParams): FilterState {
  return Object.fromEntries(
    filterKeys.flatMap((key) => {
      const value = params.get(key)?.trim();
      return value ? [[key, value]] : [];
    }),
  );
}

export function updateFilter(filters: FilterState, key: FilterKey, value: string): FilterState {
  const next = { ...filters };
  if (value) next[key] = value;
  else delete next[key];
  for (const child of descendants[key] ?? []) delete next[child];
  return next;
}

export function writeFilters(params: URLSearchParams, filters: FilterState): URLSearchParams {
  const next = new URLSearchParams(params);
  for (const key of filterKeys) {
    const value = filters[key];
    if (value) next.set(key, value);
    else next.delete(key);
  }
  return next;
}

export function filterQuery(filters: FilterState): string {
  return writeFilters(new URLSearchParams(), filters).toString();
}
