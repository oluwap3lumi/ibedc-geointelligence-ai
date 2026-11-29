# ADR 002: ArcGIS map foundation and authentication

- **Status:** accepted
- **Date:** 2026-11-23
- **Scope:** Phase 3 map foundation

## Decision

Use pinned `@arcgis/core` 5.2.7 through client-only dynamic imports. `MapView` is created and
destroyed inside a React effect so ArcGIS browser APIs never execute during server rendering.
The initial extent frames Oyo, Ogun and Kwara; it does not create or imply asset locations.

The V1 operational layer will come from a viewport- and filter-scoped GeoJSON API through the
`MapDataSource` interface. A later authenticated ArcGIS Enterprise FeatureLayer implementation can
replace that source without changing map consumers.

Esri Basemap Styles are enabled only when `NEXT_PUBLIC_ARCGIS_BASEMAP_API_KEY` is configured. This
browser-visible token must be restricted to the Basemap Styles service and approved application
origins. Without it, the map initializes with no basemap and displays an explicit configuration
notice. No credential is committed or silently substituted.

## Verified SDK behavior

- Esri licensing states that no additional JavaScript Maps SDK purchase is required when it is
  used with ArcGIS Online or ArcGIS Enterprise services. ArcGIS Location Platform uses an account,
  access token and pay-as-you-go location services.
- The Basemap Styles service requires API-key or user authentication. Installed 5.2.7 types expose
  the scoped `config.apiKeys.basemapStyles` setting.
- Installed types expose `new MapView(properties)` and `view.destroy()` for lifecycle management.
- `MapView.takeScreenshot()` returns encoded and raw map-canvas image data, but excludes DOM UI,
  popups and measurement labels. Phase 3 report snapshot UI must account for that limitation.
- The transitive Vaadin usage-statistics postinstall is explicitly denied in `package.json`; no
  telemetry install script is permitted.

## Consequences

The snapshot helper returns a PNG blob with attribution and a demo warning when the overlay
is enabled. It captures the map canvas. The current workspace downloads the blob locally.

The sidebar gateway reads `ARCGIS_ENTERPRISE_URL` when the app is built. For local Next.js
development, set it in `apps/web/.env.local`. Compose passes the root environment setting to
the web service. Use the approved HTTPS portal address without credentials, query parameters or
fragments.
An empty or invalid value hides the gateway.

The `ArcGISAdapter` interface extends `MapDataSource` for a future authenticated FeatureServer.
An implementation must honor viewport and filter requests, preserve record traceability and
coverage counts, and support cancellation. Authentication and FeatureServer configuration require
a separate decision before implementation.

- A valid referrer-restricted basemap credential is required for an Esri-hosted contextual basemap.
- The large SDK stays out of server execution and is split behind dynamic module imports, but map
  route bundle size remains a measurement target.
- Real DSS points, clustering, popups and map filtering are intentionally deferred to later Phase 3
  tasks.
