import type { EChartsCoreOption } from "echarts/core";

type ChartPoint = { label: string; value: number | null };
export type CopilotChart = {
  type: "bar" | "donut";
  series: string;
  unit: string;
  points: ChartPoint[];
  note: string;
  partial: boolean;
};

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export function copilotDownloadHref(value: unknown, apiBase: string): string | null {
  if (!record(value) || value.status !== "ready" || !record(value.download)) return null;
  const path = value.download.download_url;
  if (
    typeof path !== "string" ||
    !/^\/api\/v1\/copilot\/exports\/[0-9a-f]{32}\.[0-9]{1,12}\.[0-9a-f]{64}$/.test(path)
  )
    return null;
  try {
    return new URL(path, new URL(apiBase, window.location.origin)).href;
  } catch {
    return null;
  }
}

export function readCopilotChart(value: unknown): CopilotChart | null {
  if (!record(value) || (value.type !== "bar" && value.type !== "donut")) return null;
  const { points, series_label: series, unit, coverage_note: note, partial } = value;
  if (
    !Array.isArray(points) ||
    points.length === 0 ||
    points.length > 50 ||
    typeof series !== "string" ||
    typeof unit !== "string" ||
    typeof note !== "string" ||
    typeof partial !== "boolean"
  )
    return null;
  const parsed: ChartPoint[] = [];
  for (const point of points as unknown[]) {
    if (!record(point) || typeof point.label !== "string") return null;
    const raw = point.value;
    const numeric = typeof raw === "string" && /^\d+(\.\d+)?$/.test(raw) ? Number(raw) : raw;
    if (
      numeric !== null &&
      (typeof numeric !== "number" || !Number.isFinite(numeric) || numeric < 0)
    )
      return null;
    if (value.type === "donut" && (numeric === null || partial || !Number.isSafeInteger(numeric)))
      return null;
    parsed.push({ label: point.label, value: numeric });
  }
  return { type: value.type, series, unit, points: parsed, note, partial };
}

export function copilotChartOption(chart: CopilotChart): EChartsCoreOption {
  const common = {
    animation: false,
    aria: { enabled: true },
    tooltip: { trigger: "item", renderMode: "richText" },
  };
  const text = { color: "var(--muted-foreground)" };
  if (chart.type === "donut")
    return {
      ...common,
      series: [
        {
          type: "pie",
          name: chart.series,
          radius: ["45%", "68%"],
          label: { ...text, formatter: "{b}: {c}" },
          data: chart.points.map(({ label, value }) => ({ name: label, value })),
        },
      ],
    };
  return {
    ...common,
    grid: { left: 12, right: 24, bottom: 18, top: 12, containLabel: true },
    xAxis: { type: "value", min: 0, axisLabel: text },
    yAxis: {
      type: "category",
      inverse: true,
      axisLabel: { ...text, width: 100, overflow: "truncate" },
      data: chart.points.map((point) => point.label),
    },
    series: [{ type: "bar", name: chart.series, data: chart.points.map((point) => point.value) }],
  };
}

export type CopilotMapAction = {
  rowIds: number[];
  bounds: [number, number, number, number];
  truncated: boolean;
};

export function readCopilotMapAction(value: unknown): CopilotMapAction | null {
  if (!record(value) || value.type !== "highlight_dss" || typeof value.truncated !== "boolean")
    return null;
  const { row_ids: ids, bounds } = value;
  if (
    !Array.isArray(ids) ||
    !ids.length ||
    ids.length > 50 ||
    !ids.every((id) => typeof id === "number" && Number.isSafeInteger(id) && id > 0) ||
    !Array.isArray(bounds) ||
    bounds.length !== 4 ||
    !bounds.every((n) => typeof n === "number" && Number.isFinite(n))
  )
    return null;
  const [west, south, east, north] = bounds as [number, number, number, number];
  if (west < 2.5 || east > 15 || south < 4 || north > 14 || west > east || south > north)
    return null;
  return {
    rowIds: [...new Set(ids as number[])],
    bounds: [west, south, east, north],
    truncated: value.truncated,
  };
}

export const copilotMapKey = "ibedc-copilot-map-action";
const changeEvent = "ibedc-copilot-map-action-change";

export function storeCopilotMapAction(action: unknown) {
  const parsed = readCopilotMapAction(action);
  if (!parsed) return;
  sessionStorage.setItem(
    copilotMapKey,
    JSON.stringify({
      type: "highlight_dss",
      row_ids: parsed.rowIds,
      bounds: parsed.bounds,
      truncated: parsed.truncated,
    }),
  );
  window.dispatchEvent(new Event(changeEvent));
}

export function clearCopilotMapAction() {
  sessionStorage.removeItem(copilotMapKey);
  window.dispatchEvent(new Event(changeEvent));
}

export function subscribeToCopilotMapAction(change: () => void) {
  window.addEventListener(changeEvent, change);
  return () => window.removeEventListener(changeEvent, change);
}

export function getCopilotMapSnapshot() {
  return sessionStorage.getItem(copilotMapKey);
}
