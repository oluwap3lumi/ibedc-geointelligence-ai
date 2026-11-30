import { describe, expect, it } from "vitest";
import { bufferMapBounds, containsMapBounds, countMapPoints } from "./map-data-source";
import type { MapFeatureCollection } from "./map-data-source";

describe("buffered map coverage", () => {
  const viewport = { xmin: 3, ymin: 7, xmax: 5, ymax: 9 };
  const shifted = { xmin: 3.1, ymin: 7, xmax: 5.1, ymax: 9 };

  it("covers a short pan and stops at the supported geographic limits", () => {
    expect(containsMapBounds(bufferMapBounds(viewport), shifted)).toBe(true);
    expect(containsMapBounds(bufferMapBounds(viewport), { ...shifted, xmax: 6 })).toBe(false);
    expect(bufferMapBounds({ xmin: 2.5, ymin: 4, xmax: 15, ymax: 14 })).toEqual({
      xmin: 2.5,
      ymin: 4,
      xmax: 15,
      ymax: 14,
    });
  });

  it("counts points in view, including points on its boundary", () => {
    const features = [
      [3, 7],
      [4, 8],
      [5.1, 8],
    ].map(([x, y], id) => ({
      type: "Feature" as const,
      id,
      geometry: { type: "Point" as const, coordinates: [x, y] as [number, number] },
      properties: {
        row_id: id,
        dss_name: null,
        asset_id: null,
        state: "OYO",
        region: null,
        status: null,
        condition: "unknown",
        voltage_level: "unknown",
        feeder_pillar_metering: "unknown",
      },
    }));
    const response: MapFeatureCollection = {
      type: "FeatureCollection",
      features,
      metadata: {
        total_matches: 3,
        mappable_matches: 3,
        excluded_invalid_coordinates: 0,
        viewport_matches: 3,
        returned_features: 3,
        truncated: false,
      },
    };
    expect(countMapPoints(response, viewport)).toBe(2);
    expect(countMapPoints(response, shifted)).toBe(2);
  });
});
