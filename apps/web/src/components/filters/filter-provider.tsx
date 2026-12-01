"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { components } from "@/lib/api-types";
import {
  type FilterKey,
  type FilterState,
  readFilters,
  updateFilter,
  writeFilters,
} from "@/lib/filters";

type FilterOptions = components["schemas"]["FilterOptions"];
interface FilterContextValue {
  filters: FilterState;
  options: FilterOptions;
  loading: boolean;
  error: string | null;
  setFilter: (key: FilterKey, value: string) => void;
  clearFilters: () => void;
  hrefWithFilters: (href: string) => string;
}
const initialOptions: FilterOptions = {
  states: ["OYO", "OGUN", "KWARA"],
  regions: [],
  business_hubs: [],
  feeders: [],
  statuses: [],
  conditions: [],
  voltage_levels: [],
  feeder_pillar_metering: [],
};
const FilterContext = createContext<FilterContextValue | null>(null);

export function FilterProvider({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const searchParams = useSearchParams();
  const filters = useMemo(
    () => readFilters(new URLSearchParams(searchParams.toString())),
    [searchParams],
  );
  const [options, setOptions] = useState(initialOptions);
  const [loadedKey, setLoadedKey] = useState<string | null>(null);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const requestKey = [filters.state, filters.region, filters.business_hub_id].join("|");
  const loading = Boolean(apiBase) && loadedKey !== requestKey;
  const error = apiBase ? fetchError : "Filter service is not configured.";

  useEffect(() => {
    if (!apiBase) return;
    const controller = new AbortController();
    const query = new URLSearchParams();
    const [state, region, businessHubId] = requestKey.split("|");
    if (state) query.set("state", state);
    if (region) query.set("region", region);
    if (businessHubId) query.set("business_hub_id", businessHubId);
    fetch(`${apiBase}/filters/options?${query}`, {
      signal: controller.signal,
      credentials: "include",
    })
      .then((response) => {
        if (!response.ok) throw new Error(`Filter service returned ${response.status}`);
        return response.json() as Promise<FilterOptions>;
      })
      .then((nextOptions) => {
        setOptions(nextOptions);
        setFetchError(null);
        setLoadedKey(requestKey);
      })
      .catch((reason: unknown) => {
        if (reason instanceof DOMException && reason.name === "AbortError") return;
        setFetchError("Filter choices could not be loaded. Existing URL filters remain applied.");
        setLoadedKey(requestKey);
      });
    return () => controller.abort();
  }, [apiBase, requestKey]);

  const navigate = useCallback(
    (nextFilters: FilterState) => {
      const next = writeFilters(new URLSearchParams(searchParams.toString()), nextFilters);
      const query = next.toString();
      router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
    },
    [pathname, router, searchParams],
  );
  const setFilter = useCallback(
    (key: FilterKey, value: string) => navigate(updateFilter(filters, key, value)),
    [filters, navigate],
  );
  const clearFilters = useCallback(() => navigate({}), [navigate]);
  const hrefWithFilters = useCallback(
    (href: string) => {
      const [path, existingQuery = ""] = href.split("?", 2);
      const query = writeFilters(new URLSearchParams(existingQuery), filters).toString();
      return query ? `${path}?${query}` : path;
    },
    [filters],
  );
  const value = useMemo(
    () => ({ filters, options, loading, error, setFilter, clearFilters, hrefWithFilters }),
    [filters, options, loading, error, setFilter, clearFilters, hrefWithFilters],
  );
  return <FilterContext value={value}>{children}</FilterContext>;
}

export function useFilters() {
  const context = useContext(FilterContext);
  if (!context) throw new Error("useFilters must be used within FilterProvider");
  return context;
}
