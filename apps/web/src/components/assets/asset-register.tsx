"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import {
  columnVisibilityFeature,
  createColumnHelper,
  tableFeatures,
  useTable,
} from "@tanstack/react-table";
import { useVirtualizer } from "@tanstack/react-virtual";
import {
  ArrowDown,
  ArrowUp,
  ChevronLeft,
  ChevronRight,
  Columns3,
  Download,
  MapPin,
  Search,
  X,
} from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { useFilters } from "@/components/filters/filter-provider";
import { EmptyState, ErrorState, LoadingState } from "@/components/states/view-states";
import type { components } from "@/lib/api-types";
import { filterQuery, type FilterState } from "@/lib/filters";
import { formatNumber } from "@/lib/formatters";

type Asset = components["schemas"]["AssetSummary"];
type AssetDetail = components["schemas"]["AssetDetail"];
type AssetPage = components["schemas"]["AssetPage"];
type SortField = "asset_id" | "dss_name" | "state" | "region" | "status" | "condition" | "rating";
const features = tableFeatures({ columnVisibilityFeature });
const helper = createColumnHelper<typeof features, Asset>();
const columns = helper.columns([
  helper.accessor("asset_id", { header: "Asset ID" }),
  helper.accessor("dss_name", { header: "DSS name" }),
  helper.accessor("state", { header: "State" }),
  helper.accessor("region", { header: "Region" }),
  helper.accessor("business_hub_name", { header: "Business Hub" }),
  helper.accessor("feeder_name", { header: "Feeder" }),
  helper.accessor("status", { header: "Status" }),
  helper.accessor("condition", { header: "Condition" }),
  helper.accessor("feeder_pillar_metering", { header: "Feeder pillar metered" }),
  helper.accessor("voltage_level", { header: "Voltage" }),
  helper.accessor("rating_mva_unconfirmed", { header: "Rating (probable MVA)" }),
]);
const emptyRows: Asset[] = [];

function requestUrl(
  apiBase: string,
  filters: FilterState,
  page: number,
  pageSize: number,
  sortBy: SortField,
  direction: "asc" | "desc",
  search: string,
) {
  const params = new URLSearchParams(filterQuery(filters));
  params.set("page", String(page));
  params.set("page_size", String(pageSize));
  params.set("sort_by", sortBy);
  params.set("sort_direction", direction);
  if (search.trim()) params.set("search", search.trim());
  return `${apiBase}/assets?${params}`;
}

function CellValue({ value }: { value: unknown }) {
  if (value === null || value === undefined || value === "")
    return <span className="text-muted-foreground">—</span>;
  return <>{String(value).replaceAll("_", " ")}</>;
}

function AssetDrawer({ rowId, onClose }: { rowId: number; onClose: () => void }) {
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const closeRef = useRef<HTMLButtonElement>(null);
  const detail = useQuery<AssetDetail>({
    queryKey: ["asset-detail", rowId],
    queryFn: async () => {
      const response = await fetch(`${apiBase}/assets/rows/${rowId}`, { credentials: "include" });
      if (!response.ok) throw new Error("Asset detail unavailable");
      return response.json() as Promise<AssetDetail>;
    },
    enabled: Boolean(apiBase),
  });
  useEffect(() => {
    const previousFocus =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    closeRef.current?.focus();
    const escape = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    window.addEventListener("keydown", escape);
    return () => {
      window.removeEventListener("keydown", escape);
      previousFocus?.focus();
    };
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-50">
      <button
        type="button"
        aria-label="Close asset detail"
        onClick={onClose}
        className="absolute inset-0 bg-background/70 backdrop-blur-sm"
      />
      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="asset-detail-title"
        className="panel-surface absolute inset-y-0 right-0 w-full max-w-2xl overflow-y-auto border-l border-border p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="technical-label text-primary">Register evidence</p>
            <h2
              id="asset-detail-title"
              className="mt-1 font-heading text-3xl font-semibold uppercase"
            >
              Asset detail
            </h2>
          </div>
          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Close detail drawer"
            className="grid size-9 place-items-center rounded-lg border border-border hover:bg-muted"
          >
            <X aria-hidden="true" className="size-4" />
          </button>
        </div>
        {detail.isPending && (
          <div className="mt-8">
            <LoadingState label="Loading asset detail" />
          </div>
        )}
        {detail.isError && (
          <div className="mt-8">
            <ErrorState onRetry={() => void detail.refetch()} />
          </div>
        )}
        {detail.data && (
          <div className="mt-6 space-y-6">
            <dl className="grid gap-3 sm:grid-cols-2">
              {Object.entries(detail.data)
                .filter(([key]) => !["data_quality_issues", "id"].includes(key))
                .map(([key, value]) => (
                  <div key={key} className="rounded-xl border border-border/70 bg-card/40 p-3">
                    <dt className="text-[0.65rem] tracking-wider text-muted-foreground uppercase">
                      {key.replaceAll("_", " ")}
                    </dt>
                    <dd className="mt-1 break-words text-sm">
                      <CellValue value={value} />
                    </dd>
                  </div>
                ))}
            </dl>
            <section>
              <h3 className="font-heading text-xl font-semibold uppercase">Data-quality flags</h3>
              {detail.data.data_quality_issues.length ? (
                <ul className="mt-3 space-y-2">
                  {detail.data.data_quality_issues.map((issue) => (
                    <li
                      key={`${issue.rule_id}-${issue.field_name}`}
                      className="rounded-xl border border-warning/25 bg-warning/5 p-3"
                    >
                      <span className="text-xs font-semibold text-warning uppercase">
                        {issue.severity} · {issue.rule_id}
                      </span>
                      <p className="mt-1 text-sm text-muted-foreground">{issue.detail}</p>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-muted-foreground">
                  No named validation flags for this source row.
                </p>
              )}
            </section>
            <section className="rounded-2xl border border-dashed border-border p-5 text-center">
              <MapPin aria-hidden="true" className="mx-auto size-6 text-primary" />
              <h3 className="mt-2 font-heading text-lg font-semibold uppercase">
                Mini-map placeholder
              </h3>
              <p className="mt-1 text-xs text-muted-foreground">
                Map rendering begins in Phase 3. Coordinates shown above are source-derived only; no
                location is fabricated.
              </p>
            </section>
          </div>
        )}
      </aside>
    </div>
  );
}

export function AssetRegister() {
  const { filters } = useFilters();
  const router = useRouter();
  const searchParams = useSearchParams();
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(50);
  const [sortBy, setSortBy] = useState<SortField>("asset_id");
  const [direction, setDirection] = useState<"asc" | "desc">("asc");
  const [searchDraft, setSearchDraft] = useState("");
  const [search, setSearch] = useState("");
  const [selectedRow, setSelectedRow] = useState<number | null>(() => {
    const value = Number(searchParams.get("row"));
    return Number.isInteger(value) && value > 0 ? value : null;
  });
  const showRow = (rowId: number) => {
    const next = new URLSearchParams(searchParams.toString());
    next.set("row", String(rowId));
    router.replace(`?${next}`, { scroll: false });
    setSelectedRow(rowId);
  };
  const closeRow = () => {
    const next = new URLSearchParams(searchParams.toString());
    next.delete("row");
    router.replace(next.toString() ? `?${next}` : "/assets", { scroll: false });
    setSelectedRow(null);
  };
  const query = useQuery<AssetPage>({
    queryKey: ["assets", filters, page, pageSize, sortBy, direction, search],
    queryFn: async () => {
      const response = await fetch(
        requestUrl(apiBase ?? "", filters, page, pageSize, sortBy, direction, search),
        { credentials: "include" },
      );
      if (!response.ok) throw new Error("Asset register unavailable");
      return response.json() as Promise<AssetPage>;
    },
    placeholderData: keepPreviousData,
    enabled: Boolean(apiBase),
  });
  const rows = query.data?.rows ?? emptyRows;
  const table = useTable({ features, columns, data: rows, getRowId: (row) => String(row.id) });
  const scrollRef = useRef<HTMLDivElement>(null);
  // TanStack Virtual deliberately returns imperative functions that React Compiler cannot memoize.
  // eslint-disable-next-line react-hooks/incompatible-library
  const virtualizer = useVirtualizer({
    count: table.getRowModel().rows.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => 46,
    overscan: 8,
  });
  const exportHref = useMemo(() => {
    const params = new URLSearchParams(filterQuery(filters));
    if (search) params.set("search", search);
    return `${apiBase}/assets/export.csv?${params}`;
  }, [apiBase, filters, search]);
  const setSort = (field: SortField) => {
    setPage(1);
    if (sortBy === field) setDirection((value) => (value === "asc" ? "desc" : "asc"));
    else {
      setSortBy(field);
      setDirection("asc");
    }
  };
  if (!apiBase) return <ErrorState onRetry={() => window.location.reload()} />;
  return (
    <>
      <section className="panel-surface rounded-2xl border border-border">
        <div className="flex flex-wrap items-end gap-3 border-b border-border p-4">
          <form
            className="flex min-w-64 flex-1 items-center gap-2"
            onSubmit={(event) => {
              event.preventDefault();
              setPage(1);
              setSearch(searchDraft);
            }}
          >
            <label className="relative flex-1">
              <span className="sr-only">Search assets</span>
              <Search
                aria-hidden="true"
                className="absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
              />
              <input
                value={searchDraft}
                onChange={(event) => setSearchDraft(event.target.value)}
                placeholder="Search asset ID or DSS name"
                className="h-10 w-full rounded-lg border border-input bg-background pl-9 pr-3 text-sm outline-none focus:ring-2 focus:ring-ring"
              />
            </label>
            <button
              type="submit"
              className="h-10 rounded-lg bg-primary px-4 text-sm font-semibold text-primary-foreground"
            >
              Search
            </button>
          </form>
          <details className="relative">
            <summary className="flex h-10 list-none items-center gap-2 rounded-lg border border-input px-3 text-sm">
              <Columns3 className="size-4" />
              Columns
            </summary>
            <div className="absolute right-0 z-20 mt-2 w-56 rounded-xl border border-border bg-popover p-3 shadow-xl">
              {table.getAllLeafColumns().map((column) => (
                <label key={column.id} className="flex items-center gap-2 py-1.5 text-sm">
                  <input
                    type="checkbox"
                    checked={column.getIsVisible()}
                    onChange={column.getToggleVisibilityHandler()}
                  />
                  {String(column.columnDef.header)}
                </label>
              ))}
            </div>
          </details>
          <a
            href={exportHref}
            download
            className="inline-flex h-10 items-center gap-2 rounded-lg border border-input px-3 text-sm font-medium hover:bg-muted"
          >
            <Download className="size-4" />
            Export filtered CSV
          </a>
        </div>
        {query.isPending ? (
          <div className="p-5">
            <LoadingState label="Loading asset register" />
          </div>
        ) : query.isError ? (
          <div className="p-5">
            <ErrorState onRetry={() => void query.refetch()} />
          </div>
        ) : rows.length === 0 ? (
          <div className="p-5">
            <EmptyState
              title="No matching assets"
              description="No V1-scope register rows match the active filters and search."
            />
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <div className="min-w-[1050px]">
                <div
                  className="grid border-b border-border bg-muted/35"
                  style={{
                    gridTemplateColumns: `repeat(${table.getVisibleLeafColumns().length}, minmax(130px, 1fr))`,
                  }}
                >
                  {table.getVisibleLeafColumns().map((column) => {
                    const field =
                      column.id === "rating_mva_unconfirmed" ? "rating" : (column.id as SortField);
                    const sortable = [
                      "asset_id",
                      "dss_name",
                      "state",
                      "region",
                      "status",
                      "condition",
                      "rating",
                    ].includes(field);
                    return (
                      <button
                        key={column.id}
                        type="button"
                        disabled={!sortable}
                        aria-pressed={sortable ? sortBy === field : undefined}
                        onClick={() => sortable && setSort(field)}
                        className="flex h-11 items-center gap-1 border-r border-border px-3 text-left text-xs font-semibold uppercase last:border-r-0 disabled:cursor-default"
                      >
                        {String(column.columnDef.header)}
                        {sortBy === field &&
                          (direction === "asc" ? (
                            <ArrowUp className="size-3" />
                          ) : (
                            <ArrowDown className="size-3" />
                          ))}
                      </button>
                    );
                  })}
                </div>
                <div
                  ref={scrollRef}
                  className="relative h-[30rem] overflow-auto"
                  style={{ contain: "strict" }}
                >
                  <div style={{ height: virtualizer.getTotalSize(), position: "relative" }}>
                    {virtualizer.getVirtualItems().map((item) => {
                      const row = table.getRowModel().rows[item.index];
                      return (
                        <button
                          key={row.id}
                          type="button"
                          onClick={() => showRow(row.original.id)}
                          className="absolute left-0 grid w-full border-b border-border/60 text-left text-sm hover:bg-primary/6 focus-visible:bg-primary/10 focus-visible:outline-none"
                          style={{
                            transform: `translateY(${item.start}px)`,
                            height: item.size,
                            gridTemplateColumns: `repeat(${table.getVisibleLeafColumns().length}, minmax(130px, 1fr))`,
                          }}
                        >
                          {row.getVisibleCells().map((cell) => (
                            <span
                              key={cell.id}
                              className="truncate border-r border-border/40 px-3 py-3 last:border-r-0"
                            >
                              <CellValue value={cell.getValue()} />
                            </span>
                          ))}
                        </button>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-border p-4 text-sm">
              <p>
                {formatNumber(query.data.total)} records · Page {page} of{" "}
                {Math.max(1, Math.ceil(query.data.total / pageSize))}
              </p>
              <div className="flex items-center gap-2">
                <label className="text-xs text-muted-foreground">
                  Rows{" "}
                  <select
                    value={pageSize}
                    onChange={(event) => {
                      setPageSize(Number(event.target.value));
                      setPage(1);
                    }}
                    className="ml-1 rounded border border-input bg-background p-1"
                  >
                    <option>25</option>
                    <option>50</option>
                    <option>100</option>
                    <option>200</option>
                  </select>
                </label>
                <button
                  aria-label="Previous page"
                  disabled={page === 1}
                  onClick={() => setPage((value) => value - 1)}
                  className="grid size-8 place-items-center rounded border border-input disabled:opacity-40"
                >
                  <ChevronLeft className="size-4" />
                </button>
                <button
                  aria-label="Next page"
                  disabled={page * pageSize >= query.data.total}
                  onClick={() => setPage((value) => value + 1)}
                  className="grid size-8 place-items-center rounded border border-input disabled:opacity-40"
                >
                  <ChevronRight className="size-4" />
                </button>
              </div>
            </div>
          </>
        )}
      </section>
      {selectedRow !== null && <AssetDrawer rowId={selectedRow} onClose={closeRow} />}
    </>
  );
}
