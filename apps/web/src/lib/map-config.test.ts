import { afterEach, describe, expect, it } from "vitest";
import { getArcGisMapConfig, V1_MAP_EXTENT } from "./map-config";

describe("map configuration", () => {
  const originalKey = process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_API_KEY;
  const originalStyle = process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_STYLE;

  afterEach(() => {
    process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_API_KEY = originalKey;
    process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_STYLE = originalStyle;
  });

  it("uses a keyless authenticated-service-safe default", () => {
    delete process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_API_KEY;
    delete process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_STYLE;
    expect(getArcGisMapConfig()).toEqual({
      basemapApiKey: undefined,
      basemapStyle: "arcgis/navigation-night",
    });
  });

  it("frames the three-state V1 operating area without defining asset locations", () => {
    expect(V1_MAP_EXTENT).toMatchObject({ xmin: 2.5, ymin: 6, xmax: 6.8, ymax: 10.5 });
  });
});
