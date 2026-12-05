"use client";

import { AlertTriangle, CheckCircle2, LoaderCircle, MapPinned } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import {
  clearCopilotMapAction,
  getCopilotMapSnapshot,
  readCopilotMapAction,
  subscribeToCopilotMapAction,
} from "@/lib/copilot-actions";
import { getArcGisMapConfig, V1_MAP_EXTENT } from "@/lib/map-config";
import { useFilters } from "@/components/filters/filter-provider";
import { FilterBar } from "@/components/filters/filter-bar";
import type GeoJSONLayer from "@arcgis/core/layers/GeoJSONLayer.js";
import {
  ApiGeoJsonDataSource,
  bufferMapBounds,
  containsMapBounds,
  countMapPoints,
  type MapBounds,
  type MapFeatureCollection,
} from "@/lib/map-data-source";
import type MapView from "@arcgis/core/views/MapView.js";
import { captureMapSnapshot } from "@/lib/map-snapshot";
import { stageReportMap } from "@/lib/report-map-attachment";
import { useQuery } from "@tanstack/react-query";
import type { components } from "@/lib/api-types";
import { filterQuery } from "@/lib/filters";

type MapStatus = "loading" | "ready" | "error";
const statusColors = [
  { value: "active", label: "Active", color: "#22c7bd" },
  { value: "inactive", label: "Inactive", color: "#f59e0b" },
];
const unknownColor = "#94a3b8";
type AssetFeature = MapFeatureCollection["features"][number];
type Coordinate = [number, number];
type SpatialMode = "distance" | "nearby";

function formatDistance(metres: number) {
  return metres < 1000 ? `${Math.round(metres)} m` : `${(metres / 1000).toFixed(2)} km`;
}

export function MapWorkspace() {
  const router = useRouter();
  const workspaceRef = useRef<HTMLElement>(null);
  const [fullScreen, setFullScreen] = useState(false);
  const [workspaceError, setWorkspaceError] = useState<string>();
  const [capturing, setCapturing] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<MapStatus>("loading");
  const [error, setError] = useState<string>();
  const config = getArcGisMapConfig();
  const { filters, hrefWithFilters } = useFilters();
  const [view, setView] = useState<MapView>();
  const [coverage, setCoverage] = useState<MapFeatureCollection["metadata"]>();
  const mapActionSnapshot = useSyncExternalStore(
    subscribeToCopilotMapAction,
    getCopilotMapSnapshot,
    () => null,
  );
  const mapAction = useMemo(() => {
    try {
      return mapActionSnapshot ? readCopilotMapAction(JSON.parse(mapActionSnapshot)) : null;
    } catch {
      return null;
    }
  }, [mapActionSnapshot]);
  const [highlighted, setHighlighted] = useState(0);
  const [layerError, setLayerError] = useState(false);
  const [retry, setRetry] = useState(0);
  const layerRef = useRef<GeoJSONLayer | null>(null);
  const demoLayerRef = useRef<GeoJSONLayer | null>(null);
  const [demoVisible, setDemoVisible] = useState(false);
  const [demoError, setDemoError] = useState(false);
  const [demoDetails, setDemoDetails] = useState<string>();
  const layerSettings = useRef({ visible: true, opacity: 1 });
  const featuresRef = useRef<AssetFeature[]>([]);
  const corner = useRef<Coordinate | null>(null);
  const [selecting, setSelecting] = useState(false);
  const [firstCorner, setFirstCorner] = useState(false);
  const [selection, setSelection] = useState<AssetFeature[]>();
  const [asset, setAsset] = useState<AssetFeature>();
  const [zoomFailed, setZoomFailed] = useState(false);
  const [spatialMode, setSpatialMode] = useState<SpatialMode>();
  const [origin, setOrigin] = useState<Coordinate>();
  const [destination, setDestination] = useState<Coordinate>();
  const [radiusKm, setRadiusKm] = useState("5");
  const [invalidPoint, setInvalidPoint] = useState(false);
  const [visible, setVisible] = useState(true);
  const [opacity, setOpacity] = useState(1);
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL;

  useEffect(() => {
    if (!view || !mapAction) return;
    let disposed = false;
    const [west, south, east, north] = mapAction.bounds;
    void import("@arcgis/core/geometry/Extent.js")
      .then(({ default: Extent }) => {
        if (disposed) return;
        return view.goTo(
          new Extent({
            xmin: west - 0.002,
            ymin: south - 0.002,
            xmax: east + 0.002,
            ymax: north + 0.002,
            spatialReference: { wkid: 4326 },
          }),
          { animate: false },
        );
      })
      .catch(() => {
        if (!disposed) setZoomFailed(true);
      });
    return () => {
      disposed = true;
    };
  }, [view, mapAction]);

  useEffect(() => {
    const map = view?.map;
    if (!map || !mapAction || !coverage || !visible) return;
    const requested = new Set(mapAction.rowIds);
    const matches = featuresRef.current.filter((feature) =>
      requested.has(feature.properties.row_id),
    );
    let disposed = false;
    let removeLayer: (() => void) | undefined;
    void Promise.all([
      import("@arcgis/core/layers/GraphicsLayer.js"),
      import("@arcgis/core/Graphic.js"),
    ])
      .then(([{ default: GraphicsLayer }, { default: Graphic }]) => {
        if (disposed) return;
        const layer = new GraphicsLayer({ title: "Copilot highlights" });
        layer.addMany(
          matches.map(
            ({
              geometry: {
                coordinates: [longitude, latitude],
              },
            }) =>
              new Graphic({
                geometry: { type: "point", longitude, latitude, spatialReference: { wkid: 4326 } },
                symbol: {
                  type: "simple-marker",
                  color: "#fde047",
                  size: 11,
                  outline: { color: "#111827", width: 2 },
                },
              }),
          ),
        );
        map.add(layer);
        removeLayer = () => {
          if (!map.destroyed) map.remove(layer);
          layer.destroy();
        };
        setHighlighted(matches.length);
      })
      .catch(() => {
        if (!disposed) setHighlighted(0);
      });
    return () => {
      disposed = true;
      removeLayer?.();
    };
  }, [view, mapAction, coverage, visible]);

  useEffect(() => {
    const syncFullScreen = () => setFullScreen(document.fullscreenElement === workspaceRef.current);
    document.addEventListener("fullscreenchange", syncFullScreen);
    return () => document.removeEventListener("fullscreenchange", syncFullScreen);
  }, []);

  async function toggleFullScreen() {
    const workspace = workspaceRef.current;
    if (!workspace) return;
    setWorkspaceError(undefined);
    try {
      if (document.fullscreenElement === workspace) await document.exitFullscreen();
      else await workspace.requestFullscreen();
    } catch {
      setWorkspaceError("Full-screen mode is unavailable in this browser.");
    }
  }

  async function downloadSnapshot(forReport = false) {
    if (!view || capturing) return;
    setWorkspaceError(undefined);
    setCapturing(true);
    try {
      const png = await captureMapSnapshot(view, demoVisible);
      if (forReport) {
        await stageReportMap(png, demoVisible);
        if (document.fullscreenElement === workspaceRef.current) await document.exitFullscreen();
        router.push(hrefWithFilters("/reports"));
        return;
      }
      const url = URL.createObjectURL(png);
      const link = document.createElement("a");
      link.href = url;
      link.download = demoVisible ? "ibedc-map-demo.png" : "ibedc-map.png";
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch {
      setWorkspaceError("The map snapshot could not be created. Try again.");
    } finally {
      setCapturing(false);
    }
  }
  const radius = Number(radiusKm);
  const validRadius = radius > 0 && radius <= 100;
  const filterParams = filterQuery(filters);
  const spatialResult = useQuery({
    queryKey: ["map-spatial", spatialMode, origin, destination, radius, filterParams],
    enabled: Boolean(
      apiBase &&
      origin &&
      (spatialMode === "distance" ? destination : spatialMode === "nearby" && validRadius),
    ),
    queryFn: async ({ signal }) => {
      if (!origin || !spatialMode) throw new Error("Missing map origin");
      const params = new URLSearchParams(spatialMode === "nearby" ? filterParams : "");
      params.set("longitude", String(origin[0]));
      params.set("latitude", String(origin[1]));
      if (spatialMode === "distance" && destination) {
        params.set("end_longitude", String(destination[0]));
        params.set("end_latitude", String(destination[1]));
      } else {
        params.set("radius_metres", String(radius * 1000));
      }
      const response = await fetch(`${apiBase}/map/${spatialMode}?${params}`, {
        signal,
        credentials: "include",
      });
      if (!response.ok) throw new Error("Spatial query failed");
      return (await response.json()) as components["schemas"][
        "DistanceMeasurement" | "NearbyAssets"];
    },
    retry: false,
  });

  useEffect(() => {
    if (!view || (!visible && !spatialMode && !demoVisible)) return;
    let current = true;
    let click = 0;
    const diagnostics =
      process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_MAP_HIT_DIAGNOSTICS === "1";
    const diagnose = (stage: string, details?: object) => {
      if (diagnostics) {
        console.debug("[map-hit] " + JSON.stringify({ stage, ...details }));
      }
    };
    const pointerHandles = diagnostics
      ? (["pointer-down", "pointer-up", "hold", "drag"] as const).map((type) =>
          view.on(type, (event) => {
            diagnose(event.type, {
              time: Math.round(event.native.timeStamp),
              button: event.button,
            });
          }),
        )
      : [];
    // Handle selection on pointer release without waiting for double-click recognition.
    const handle = view.on("immediate-click", (event) => {
      const clickId = ++click;
      diagnose("immediate-click", { time: Math.round(event.native.timeStamp) });
      if (spatialMode) {
        const { longitude, latitude } = event.mapPoint;
        if (
          longitude == null ||
          latitude == null ||
          longitude < 2.5 ||
          longitude > 15 ||
          latitude < 4 ||
          latitude > 14
        ) {
          setInvalidPoint(true);
          return;
        }
        setInvalidPoint(false);
        if (spatialMode === "distance" && origin && !destination) {
          setDestination([longitude, latitude]);
        } else {
          setOrigin([longitude, latitude]);
          setDestination(undefined);
        }
        return;
      }
      if (selecting) {
        const { longitude, latitude } = event.mapPoint;
        if (longitude == null || latitude == null || !layerRef.current) return;
        if (!corner.current) {
          corner.current = [longitude, latitude];
          setFirstCorner(true);
          return;
        }
        const [west, south] = corner.current;
        setSelection(
          featuresRef.current.filter(
            ({
              geometry: {
                coordinates: [x, y],
              },
            }) =>
              x >= Math.min(west, longitude) &&
              x <= Math.max(west, longitude) &&
              y >= Math.min(south, latitude) &&
              y <= Math.max(south, latitude),
          ),
        );
        corner.current = null;
        setFirstCorner(false);
        setSelecting(false);
        return;
      }
      const layer = layerRef.current;
      const demoLayer = demoLayerRef.current;
      const include = [visible ? layer : null, demoVisible ? demoLayer : null].filter(
        (candidate) => candidate !== null,
      );
      diagnose("click", { layers: include.length });
      if (!include.length) return;
      void view
        .hitTest(event, { include })
        .then(({ results }) => {
          if (!current || clickId !== click || layer !== layerRef.current) {
            diagnose("stale", {
              current,
              latestClick: clickId === click,
              sameLayer: layer === layerRef.current,
            });
            return;
          }
          const hit = results.find((result) => result.type === "graphic");
          diagnose("hit", {
            results: results.length,
            graphic: Boolean(hit),
            aggregate: hit?.graphic.isAggregate === true,
          });
          setDemoDetails(undefined);
          if (hit?.type === "graphic" && demoLayer && hit.graphic.layer === demoLayer) {
            const label: unknown = hit.graphic.attributes?.label;
            setAsset(undefined);
            setDemoDetails(typeof label === "string" ? label : "Illustrative feeder feature");
            return;
          }
          if (hit?.type === "graphic" && hit.graphic.isAggregate) {
            setAsset(undefined);
            void view
              .goTo(
                { target: hit.graphic.geometry ?? event.mapPoint, scale: view.scale / 4 },
                { animate: false },
              )
              .catch(() => {
                if (current) setZoomFailed(true);
              });
            return;
          }
          const rowId: unknown =
            hit?.type === "graphic" ? hit.graphic.attributes?.row_id : undefined;
          const asset = featuresRef.current.find((feature) => feature.properties.row_id === rowId);
          diagnose("lookup", { idType: typeof rowId, matched: Boolean(asset) });
          setAsset(asset);
        })
        .catch(() => {
          diagnose("error");
          if (current && clickId === click) setAsset(undefined);
        });
    });
    return () => {
      current = false;
      handle.remove();
      pointerHandles.forEach((pointerHandle) => pointerHandle.remove());
    };
  }, [view, visible, selecting, spatialMode, origin, destination, demoVisible]);

  function changeSpatialMode(mode?: SpatialMode) {
    setSpatialMode(mode);
    setOrigin(undefined);
    setDestination(undefined);
    setInvalidPoint(false);
    setAsset(undefined);
    setSelecting(false);
    setFirstCorner(false);
    corner.current = null;
  }

  async function zoomToSelection() {
    if (!view || !selection?.length) return;
    setZoomFailed(false);
    const coordinates = selection.map(({ geometry }) => geometry.coordinates);
    const xs = coordinates.map(([x]) => x);
    const ys = coordinates.map(([, y]) => y);
    try {
      const { default: Extent } = await import("@arcgis/core/geometry/Extent.js");
      await view.goTo(
        new Extent({
          xmin: Math.min(...xs) - 0.002,
          xmax: Math.max(...xs) + 0.002,
          ymin: Math.min(...ys) - 0.002,
          ymax: Math.max(...ys) + 0.002,
          spatialReference: { wkid: 4326 },
        }),
        { animate: false },
      );
    } catch {
      setZoomFailed(true);
    }
  }

  useEffect(() => {
    layerSettings.current = { visible, opacity };
    if (layerRef.current) {
      layerRef.current.visible = visible;
      layerRef.current.opacity = opacity;
    }
  }, [visible, opacity]);

  useEffect(() => {
    const map = view?.map;
    if (!view || !map || !apiBase || !demoVisible) return;
    let disposed = false;
    let layer: GeoJSONLayer | undefined;
    let layerUrl: string | undefined;
    const controller = new AbortController();
    void import("@arcgis/core/layers/GeoJSONLayer.js")
      .then(async ({ default: GeoJSONLayer }) => {
        const response = await fetch(`${apiBase}/map/demo-network.geojson`, {
          credentials: "include",
          signal: controller.signal,
        });
        if (!response.ok) throw new Error("Demo layer unavailable");
        const source = await response.blob();
        if (disposed) return;
        layerUrl = URL.createObjectURL(source);
        layer = new GeoJSONLayer({
          url: layerUrl,
          title: "DEMO DATA · Feeder routes and connectivity",
          renderer: {
            type: "unique-value",
            field: "kind",
            uniqueValueInfos: [
              {
                value: "route",
                symbol: { type: "simple-line", color: "#c084fc", width: 3, style: "dash" },
              },
              {
                value: "connectivity",
                symbol: { type: "simple-line", color: "#f0abfc", width: 2, style: "short-dash" },
              },
            ],
          },
        });
        map.add(layer);
        await view.whenLayerView(layer);
        if (!disposed) demoLayerRef.current = layer;
      })
      .catch(() => {
        if (!disposed) setDemoError(true);
      });
    return () => {
      disposed = true;
      controller.abort();
      demoLayerRef.current = null;
      if (layer) {
        if (!map.destroyed) map.remove(layer);
        layer.destroy();
      }
      if (layerUrl) URL.revokeObjectURL(layerUrl);
    };
  }, [view, apiBase, demoVisible]);

  useEffect(() => {
    let disposed = false;
    let destroyView: (() => void) | undefined;

    async function initializeMap() {
      if (!containerRef.current) return;
      try {
        const [{ default: ArcGISMap }, { default: MapView }, { default: esriConfig }] =
          await Promise.all([
            import("@arcgis/core/Map.js"),
            import("@arcgis/core/views/MapView.js"),
            import("@arcgis/core/config.js"),
          ]);
        if (disposed || !containerRef.current) return;

        if (config.basemapApiKey) {
          esriConfig.apiKeys.basemapStyles = config.basemapApiKey;
        }
        const map = new ArcGISMap({
          basemap: config.basemapApiKey ? config.basemapStyle : null,
        });
        const view = new MapView({
          container: containerRef.current,
          map,
          spatialReference: config.basemapApiKey ? { wkid: 3857 } : { wkid: 4326 },
          extent: V1_MAP_EXTENT,
          constraints: { minZoom: 5 },
        });
        destroyView = () => view.destroy();
        await view.when();
        if (!disposed) {
          setView(view);
          setStatus("ready");
        }
      } catch (reason) {
        if (disposed) return;
        setError(reason instanceof Error ? reason.message : "The map could not be initialized.");
        setStatus("error");
      }
    }

    void initializeMap();
    return () => {
      disposed = true;
      destroyView?.();
    };
  }, [config.basemapApiKey, config.basemapStyle]);

  useEffect(() => {
    if (!view || !apiBase) return;
    const map = view.map;
    if (!map) return;
    const source = new ApiGeoJsonDataSource(`${apiBase}/map/assets.geojson`);
    let disposed = false;
    let request: AbortController | undefined;
    let cleanupLayer: (() => void) | undefined;
    let unwatch: (() => void) | undefined;
    let cached: { bounds: MapBounds; result: MapFeatureCollection } | undefined;
    void Promise.all([
      import("@arcgis/core/layers/GeoJSONLayer.js"),
      import("@arcgis/core/core/reactiveUtils.js"),
      import("@arcgis/core/geometry/support/webMercatorUtils.js"),
    ])
      .then(([{ default: GeoJSONLayer }, { watch, whenOnce }, { webMercatorToGeographic }]) => {
        if (disposed) return;
        const handle = watch(
          () => (view.stationary ? view.extent : null),
          async (extent) => {
            request?.abort();
            if (!extent) return;
            setAsset(undefined);
            setLayerError(false);
            const geographic = extent.spatialReference.isWebMercator
              ? webMercatorToGeographic(extent)
              : extent;
            if (geographic.type !== "extent") {
              setLayerError(true);
              return;
            }
            const bounds = {
              xmin: Math.max(2.5, geographic.xmin),
              ymin: Math.max(4, geographic.ymin),
              xmax: Math.min(15, geographic.xmax),
              ymax: Math.min(14, geographic.ymax),
            };
            if (bounds.xmin >= bounds.xmax || bounds.ymin >= bounds.ymax) {
              setCoverage({
                total_matches: 0,
                mappable_matches: 0,
                excluded_invalid_coordinates: 0,
                viewport_matches: 0,
                returned_features: 0,
                truncated: false,
              });
              return;
            }
            if (cached && containsMapBounds(cached.bounds, bounds)) {
              const count = countMapPoints(cached.result, bounds);
              setCoverage({
                ...cached.result.metadata,
                viewport_matches: count,
                returned_features: count,
              });
              return;
            }
            cleanupLayer?.();
            cleanupLayer = undefined;
            cached = undefined;
            featuresRef.current = [];
            setCoverage(undefined);
            const controller = new AbortController();
            request = controller;
            try {
              let fetchedBounds = bufferMapBounds(bounds);
              let result = await source.load({ bounds: fetchedBounds, filters }, controller.signal);
              if (controller.signal.aborted) return;
              if (result.metadata.truncated) {
                fetchedBounds = bounds;
                result = await source.load({ bounds, filters }, controller.signal);
              }
              if (controller.signal.aborted) return;
              if (result.features.length) {
                const url = URL.createObjectURL(
                  new Blob([JSON.stringify(result)], { type: "application/geo+json" }),
                );
                const layer = new GeoJSONLayer({
                  url,
                  ...layerSettings.current,
                  featureReduction: { type: "cluster" },
                  renderer: {
                    type: "unique-value",
                    field: "status",
                    defaultSymbol: { type: "simple-marker", color: unknownColor, size: 6 },
                    uniqueValueInfos: statusColors.map(({ value, color }) => ({
                      value,
                      symbol: { type: "simple-marker", color, size: 6 },
                    })),
                  },
                });
                cleanupLayer = () => {
                  if (layerRef.current === layer) layerRef.current = null;
                  if (!map.destroyed) map.remove(layer);
                  layer.destroy();
                  URL.revokeObjectURL(url);
                };
                map.add(layer);
                const layerView = await view.whenLayerView(layer);
                await whenOnce(() => !layerView.updating, controller.signal);
                if (controller.signal.aborted) return;
                layer.visible = layerSettings.current.visible;
                layer.opacity = layerSettings.current.opacity;
                layerRef.current = layer;
              }
              if (!controller.signal.aborted) {
                featuresRef.current = result.features;
                if (!result.metadata.truncated) cached = { bounds: fetchedBounds, result };
                const count = countMapPoints(result, bounds);
                setCoverage({
                  ...result.metadata,
                  returned_features: count,
                  viewport_matches: result.metadata.truncated
                    ? result.metadata.viewport_matches
                    : count,
                });
              }
            } catch {
              if (!controller.signal.aborted) {
                cleanupLayer?.();
                cleanupLayer = undefined;
                setLayerError(true);
              }
            }
          },
          { initial: true },
        );
        unwatch = () => handle.remove();
      })
      .catch(() => {
        if (!disposed) setLayerError(true);
      });
    return () => {
      disposed = true;
      unwatch?.();
      request?.abort();
      cleanupLayer?.();
    };
  }, [view, apiBase, filters, retry]);

  return (
    <section
      ref={workspaceRef}
      className={fullScreen ? "space-y-4 overflow-auto bg-background p-4" : "space-y-4"}
      aria-labelledby="map-workspace-title"
    >
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="technical-label text-primary">Geographic intelligence</p>
          <h1 id="map-workspace-title" className="mt-1 text-4xl font-semibold tracking-tight">
            Network Map
          </h1>
          <p className="mt-2 max-w-3xl text-sm text-muted-foreground">
            Distribution substations in Oyo, Ogun and Kwara with validated workbook coordinates.
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-full border bg-card px-3 py-2 text-xs text-muted-foreground">
          {config.basemapApiKey ? (
            <CheckCircle2 className="size-4 text-success" aria-hidden="true" />
          ) : (
            <AlertTriangle className="size-4 text-warning" aria-hidden="true" />
          )}
          {config.basemapApiKey ? "Basemap authentication configured" : "Basemap key required"}
        </div>
      </header>
      {mapAction ? (
        <div className="flex flex-wrap items-center gap-3 rounded-lg border bg-card p-3 text-sm">
          <p role="status">
            Copilot highlights · {visible && coverage ? highlighted : 0} of{" "}
            {mapAction.rowIds.length} requested IDs loaded
            {mapAction.truncated ? " · Result capped" : ""}
          </p>
          <button type="button" className="underline" onClick={clearCopilotMapAction}>
            Clear Copilot highlights
          </button>
        </div>
      ) : null}
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <button
          type="button"
          className="rounded-md border px-3 py-2"
          aria-pressed={fullScreen}
          onClick={() => void toggleFullScreen()}
        >
          {fullScreen ? "Exit full screen" : "Full-screen map"}
        </button>
        <button
          type="button"
          className="rounded-md border px-3 py-2"
          disabled={!view || capturing}
          onClick={() => void downloadSnapshot()}
        >
          {capturing ? "Creating snapshot…" : "Download map snapshot"}
        </button>
        <button
          type="button"
          className="rounded-md border px-3 py-2"
          disabled={!view || capturing}
          onClick={() => void downloadSnapshot(true)}
        >
          Use map snapshot in a report
        </button>
        {workspaceError ? <p role="alert">{workspaceError}</p> : null}
      </div>

      <FilterBar />
      <fieldset className="panel-surface flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl border p-4">
        <legend className="px-2 text-sm font-medium">Map layers</legend>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={visible}
            onChange={(event) => setVisible(event.target.checked)}
          />
          Show DSS assets
        </label>
        <label className="flex flex-wrap items-center gap-2 text-sm">
          DSS layer opacity
          <input
            type="range"
            min={0}
            max={100}
            step={5}
            value={Math.round(opacity * 100)}
            aria-valuetext={`${Math.round(opacity * 100)}%`}
            onChange={(event) => setOpacity(event.target.valueAsNumber / 100)}
          />
          <span aria-hidden="true">{Math.round(opacity * 100)}%</span>
        </label>
        <ul aria-label="DSS operating status legend" className="flex flex-wrap gap-3 text-sm">
          {[...statusColors, { value: "unknown", label: "Unknown", color: unknownColor }].map(
            ({ value, label, color }) => (
              <li key={value} className="flex items-center gap-1.5">
                <span
                  aria-hidden="true"
                  className="size-2.5 rounded-full"
                  style={{ backgroundColor: color }}
                />
                {label}
              </li>
            ),
          )}
        </ul>
        <p className="text-xs text-muted-foreground">Clusters use the most common status.</p>
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={demoVisible}
            disabled={!view || !apiBase || capturing}
            onChange={(event) => {
              setDemoVisible(event.target.checked);
              setDemoDetails(undefined);
              setDemoError(false);
            }}
          />
          Feeder routes and connectivity <strong>DEMO DATA</strong>
        </label>
        {demoVisible ? (
          <p className="text-sm" aria-label="Demo network legend">
            <strong>DEMO DATA</strong> · Dashed purple routes and pink branches are illustrative.
          </p>
        ) : null}
        {demoError ? (
          <p role="alert">The demo overlay could not load. Toggle it to retry.</p>
        ) : null}
      </fieldset>
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <button
          type="button"
          className="rounded-md border px-3 py-2"
          aria-pressed={selecting}
          disabled={!visible || !coverage?.returned_features}
          onClick={() => {
            corner.current = null;
            setFirstCorner(false);
            setAsset(undefined);
            setSelection(undefined);
            setZoomFailed(false);
            changeSpatialMode(undefined);
            setSelecting(!selecting);
          }}
        >
          {selecting ? "Cancel rectangle selection" : "Select rectangle"}
        </button>
        <p role="status">
          {selecting
            ? firstCorner
              ? "Click the opposite corner."
              : "Click the first corner on the map."
            : selection
              ? `${selection.length.toLocaleString()} loaded assets selected · ${selection.filter(({ properties }) => properties.status === "inactive").length.toLocaleString()} inactive`
              : ""}
        </p>
        {selection?.length ? (
          <button
            type="button"
            className="rounded-md border px-3 py-2"
            onClick={() => void zoomToSelection()}
          >
            Zoom to selection
          </button>
        ) : null}
        {selection ? (
          <button type="button" onClick={() => setSelection(undefined)}>
            Clear selection
          </button>
        ) : null}
        {zoomFailed ? <p role="alert">Could not zoom to the result.</p> : null}
      </div>
      <fieldset className="rounded-xl border bg-card p-4 text-sm">
        <legend className="px-2 font-medium">Spatial tools</legend>
        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            className="rounded-md border px-3 py-2"
            disabled={!view || !apiBase}
            aria-pressed={spatialMode === "distance"}
            onClick={() => changeSpatialMode(spatialMode === "distance" ? undefined : "distance")}
          >
            Measure distance
          </button>
          <button
            type="button"
            className="rounded-md border px-3 py-2"
            disabled={!view || !apiBase}
            aria-pressed={spatialMode === "nearby"}
            onClick={() => changeSpatialMode(spatialMode === "nearby" ? undefined : "nearby")}
          >
            Find nearby DSS
          </button>
          {spatialMode === "nearby" ? (
            <label className="flex items-center gap-2">
              Radius (km)
              <input
                className="w-24 rounded border px-2 py-1"
                type="number"
                min="0.1"
                max="100"
                step="0.1"
                value={radiusKm}
                onChange={(event) => setRadiusKm(event.target.value)}
              />
            </label>
          ) : null}
        </div>
        {spatialMode ? (
          <p role="status" className="mt-2">
            {invalidPoint
              ? "Choose a point inside the supported Nigeria bounds."
              : spatialMode === "nearby" && !validRadius
                ? "Enter a radius greater than 0 and up to 100 km."
                : !origin
                  ? "Click the starting point on the map."
                  : spatialMode === "distance" && !destination
                    ? "Click the second point on the map."
                    : spatialResult.isFetching
                      ? "Calculating…"
                      : "Click the map again to start a new result."}
          </p>
        ) : null}
        {spatialResult.isError && spatialMode ? (
          <button type="button" className="underline" onClick={() => void spatialResult.refetch()}>
            Spatial query failed. Retry
          </button>
        ) : null}
        {spatialResult.data && "distance_metres" in spatialResult.data ? (
          <p className="mt-2 font-medium">
            Straight-line distance · {formatDistance(spatialResult.data.distance_metres)}
          </p>
        ) : null}
        {spatialResult.data && "rows" in spatialResult.data ? (
          <div className="mt-2">
            <p className="font-medium">
              Showing {spatialResult.data.rows.length} of{" "}
              {spatialResult.data.total.toLocaleString()} nearby DSS records
            </p>
            <ul className="mt-2 max-h-48 space-y-1 overflow-auto">
              {spatialResult.data.rows.map((row) => (
                <li key={row.row_id}>
                  <Link
                    className="text-primary underline"
                    href={hrefWithFilters(`/assets?row=${row.row_id}`)}
                  >
                    {row.dss_name || row.asset_id || "Distribution substation"}
                  </Link>
                  {" · "}
                  {formatDistance(row.distance_metres)}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </fieldset>
      <div
        className={`panel-surface relative overflow-hidden rounded-2xl border ${fullScreen ? "min-h-[70vh]" : "min-h-[34rem]"}`}
      >
        <div
          ref={containerRef}
          className="absolute inset-0 bg-[radial-gradient(circle_at_center,var(--secondary),var(--background))]"
          aria-label="Interactive map of the IBEDC V1 geographic scope"
          role="application"
          tabIndex={0}
        />

        {status === "loading" ? (
          <div className="pointer-events-none absolute inset-0 grid place-items-center bg-background/65 backdrop-blur-sm">
            <div className="flex items-center gap-3 rounded-xl border bg-card px-4 py-3 text-sm">
              <LoaderCircle className="size-5 animate-spin text-primary" aria-hidden="true" />
              Initializing secure map workspace
            </div>
          </div>
        ) : null}

        {status === "error" ? (
          <div className="absolute inset-0 grid place-items-center bg-background/90 p-6">
            <div className="max-w-md rounded-2xl border border-danger/40 bg-card p-6 text-center">
              <AlertTriangle className="mx-auto size-8 text-danger" aria-hidden="true" />
              <h2 className="mt-3 text-xl font-semibold">Map initialization failed</h2>
              <p className="mt-2 text-sm text-muted-foreground">{error}</p>
            </div>
          </div>
        ) : null}

        <div className="absolute top-4 right-4 rounded-xl border bg-card/95 px-3 py-2 shadow-lg backdrop-blur">
          <div className="flex items-center gap-2 text-sm font-medium">
            <MapPinned className="size-4 text-primary" aria-hidden="true" />
            DSS asset layer
          </div>
          <p role="status" className="mt-1 text-xs text-muted-foreground">
            {!apiBase
              ? "Map API is not configured."
              : layerError
                ? "Asset layer could not load."
                : coverage
                  ? `${coverage.returned_features.toLocaleString()} in view${visible ? "" : " · layer hidden"}`
                  : "Loading assets…"}
          </p>
          {coverage && coverage.total_matches > 0 ? (
            <p className="text-xs text-muted-foreground">
              {coverage.mappable_matches.toLocaleString()} of{" "}
              {coverage.total_matches.toLocaleString()} matched records mappable
              {coverage.truncated ? " · Zoom in to see all points in this area" : ""}
            </p>
          ) : null}
          {layerError ? (
            <button type="button" onClick={() => setRetry(retry + 1)}>
              Retry asset layer
            </button>
          ) : null}
        </div>

        {!config.basemapApiKey && status === "ready" ? (
          <div className="absolute right-4 bottom-4 max-w-sm rounded-xl border border-warning/35 bg-card/95 p-3 text-xs shadow-lg backdrop-blur">
            Add a referrer-restricted basemap token through
            <code className="mx-1 text-foreground">NEXT_PUBLIC_ARCGIS_BASEMAP_API_KEY</code>
            to enable Esri Basemap Styles.
          </div>
        ) : null}
        {demoVisible && demoDetails ? (
          <aside
            aria-label="Demo feeder details"
            className="absolute bottom-4 left-4 max-w-xs rounded-xl border bg-card p-4 shadow-lg"
          >
            <strong>DEMO DATA</strong>
            <p>{demoDetails}</p>
            <p className="text-sm">Illustrative feeder geometry and connectivity.</p>
            <button type="button" onClick={() => setDemoDetails(undefined)}>
              Close
            </button>
          </aside>
        ) : null}
        {asset && visible ? (
          <aside
            aria-label="DSS details"
            className="absolute bottom-4 left-4 max-w-xs rounded-xl border bg-card p-4 shadow-lg"
          >
            <div className="flex items-start justify-between gap-4">
              <h2 className="text-lg font-semibold">
                {asset.properties.dss_name || "Distribution substation"}
              </h2>
              <button type="button" onClick={() => setAsset(undefined)}>
                Close
              </button>
            </div>
            <p className="text-sm">{asset.properties.asset_id || "Asset ID unavailable"}</p>
            <p className="text-sm">
              {asset.properties.state} · {asset.properties.status || "Unknown"}
            </p>
            <p className="text-sm">
              Condition{" "}
              <span className="rounded bg-secondary px-2 py-0.5">{asset.properties.condition}</span>
            </p>
            <Link
              className="mt-2 inline-block text-primary underline"
              href={hrefWithFilters(`/assets?row=${asset.properties.row_id}`)}
            >
              Open register record
            </Link>
          </aside>
        ) : null}
      </div>
    </section>
  );
}
