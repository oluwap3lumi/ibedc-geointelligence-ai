"use client";

import { AlertTriangle, CheckCircle2, LoaderCircle, MapPinned } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { getArcGisMapConfig, V1_MAP_EXTENT } from "@/lib/map-config";

type MapStatus = "loading" | "ready" | "error";

export function MapWorkspace() {
  const containerRef = useRef<HTMLDivElement>(null);
  const [status, setStatus] = useState<MapStatus>("loading");
  const [error, setError] = useState<string>();
  const config = getArcGisMapConfig();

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
          extent: V1_MAP_EXTENT,
          constraints: { minZoom: 5 },
        });
        destroyView = () => view.destroy();
        await view.when();
        if (!disposed) setStatus("ready");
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

  return (
    <section className="space-y-4" aria-labelledby="map-workspace-title">
      <header className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="technical-label text-primary">Geographic intelligence</p>
          <h1 id="map-workspace-title" className="mt-1 text-4xl font-semibold tracking-tight">
            Network Map
          </h1>
          <p className="mt-2 max-w-3xl text-sm text-muted-foreground">
            Oyo, Ogun and Kwara workspace. Asset points will use only validated workbook
            coordinates; no synthetic locations are permitted.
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

      <div className="panel-surface relative min-h-[34rem] overflow-hidden rounded-2xl border">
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

        <div className="pointer-events-none absolute top-4 left-4 rounded-xl border bg-card/95 px-3 py-2 shadow-lg backdrop-blur">
          <div className="flex items-center gap-2 text-sm font-medium">
            <MapPinned className="size-4 text-primary" aria-hidden="true" />
            Asset layer pending Task 2
          </div>
          <p className="mt-1 text-xs text-muted-foreground">No DSS points are loaded yet.</p>
        </div>

        {!config.basemapApiKey && status === "ready" ? (
          <div className="absolute right-4 bottom-4 max-w-sm rounded-xl border border-warning/35 bg-card/95 p-3 text-xs shadow-lg backdrop-blur">
            Add a referrer-restricted basemap token through
            <code className="mx-1 text-foreground">NEXT_PUBLIC_ARCGIS_BASEMAP_API_KEY</code>
            to enable Esri Basemap Styles.
          </div>
        ) : null}
      </div>
    </section>
  );
}
