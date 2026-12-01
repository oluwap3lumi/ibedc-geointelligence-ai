import type { FilterState } from "@/lib/filters";
import type { components } from "@/lib/api-types";

export type MapBounds = {
  xmin: number;
  ymin: number;
  xmax: number;
  ymax: number;
};

export type MapFeatureCollection = components["schemas"]["MapFeatureCollection"];

export function bufferMapBounds(bounds: MapBounds): MapBounds {
  const horizontal = (bounds.xmax - bounds.xmin) / 4;
  const vertical = (bounds.ymax - bounds.ymin) / 4;
  return {
    xmin: Math.max(2.5, bounds.xmin - horizontal),
    ymin: Math.max(4, bounds.ymin - vertical),
    xmax: Math.min(15, bounds.xmax + horizontal),
    ymax: Math.min(14, bounds.ymax + vertical),
  };
}

export function containsMapBounds(outer: MapBounds, inner: MapBounds): boolean {
  return (
    outer.xmin <= inner.xmin &&
    outer.ymin <= inner.ymin &&
    outer.xmax >= inner.xmax &&
    outer.ymax >= inner.ymax
  );
}

export function countMapPoints(result: MapFeatureCollection, bounds: MapBounds): number {
  return result.features.filter(
    ({
      geometry: {
        coordinates: [x, y],
      },
    }) => x >= bounds.xmin && x <= bounds.xmax && y >= bounds.ymin && y <= bounds.ymax,
  ).length;
}

export type MapDataRequest = {
  bounds: MapBounds;
  filters: FilterState;
};

export interface MapDataSource {
  readonly id: string;
  readonly kind: "geojson" | "feature-layer";
  load(request: MapDataRequest, signal?: AbortSignal): Promise<MapFeatureCollection>;
}

export class ApiGeoJsonDataSource implements MapDataSource {
  readonly id = "ibedc-dss-geojson";
  readonly kind = "geojson" as const;

  constructor(private readonly endpoint: string) {}

  async load(request: MapDataRequest, signal?: AbortSignal): Promise<MapFeatureCollection> {
    const url = new URL(this.endpoint, window.location.origin);
    for (const [key, value] of Object.entries(request.bounds)) {
      url.searchParams.set(key, String(value));
    }
    url.searchParams.set("limit", "20000");
    Object.entries(request.filters).forEach(([key, value]) => {
      if (value) url.searchParams.set(key, value);
    });
    const response = await fetch(url, { signal, credentials: "include" });
    if (!response.ok) throw new Error(`Map data request failed with status ${response.status}`);
    return (await response.json()) as MapFeatureCollection;
  }
}
