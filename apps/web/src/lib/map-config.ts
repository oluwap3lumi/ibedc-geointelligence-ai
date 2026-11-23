export const V1_MAP_EXTENT = {
  xmin: 2.5,
  ymin: 6,
  xmax: 6.8,
  ymax: 10.5,
  spatialReference: { wkid: 4326 },
} as const;

export type ArcGisMapConfig = {
  basemapApiKey?: string;
  basemapStyle: string;
};

export function getArcGisMapConfig(): ArcGisMapConfig {
  return {
    basemapApiKey: process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_API_KEY?.trim() || undefined,
    basemapStyle: process.env.NEXT_PUBLIC_ARCGIS_BASEMAP_STYLE?.trim() || "arcgis/navigation-night",
  };
}
