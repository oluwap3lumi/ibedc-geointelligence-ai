# Changelog

All notable changes to this project will be documented in this file. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and releases use Semantic Versioning.

## [Unreleased]

### Deployment

- Add a manually triggered CI rehearsal for rollback to a schema-compatible image pair.
- Add a GitHub Pages build for the public interface preview.

### Documentation

- Record the Phase 5 release evidence and remaining private hosting checks.

## [0.5.0] - 2026-12-05

### Fixed

- Capture browser and ArcGIS pointer sequences when the synthetic DSS browser test fails.
- Handle map selection on ArcGIS pointer release.
- Target the rendered DSS marker in the browser smoke test and retain synthetic traces on CI failures.
- Center cluster zoom on the marker, use map scale in keyless views, and wait for filtered points to become interactive.
- Generate Next.js route types before standalone type checking on clean checkouts.

### Deployment

- Smoke-test both production images together with isolated synthetic PostGIS in CI.
- Add non-root production API and Next.js images, a private Compose stack with migration
  ordering, a database readiness probe and a recovery runbook.

### Security

- Apply Debian's OpenSSL security update to the production API image.
- Upgrade apt, zstd and zlib in the production API image to the Debian fixed versions or newer.
- Patch Debian packages in the web runtime and omit the bundled npm installation from it.
- Bound sign-in, Copilot and export requests, expire generated files automatically, add
  browser response headers and audit Python dependencies and development images in CI.
- Update the transitive Windows dependency `cross-spawn` to resolve the critical npm advisory.

### Added

- Persistent audit events and a filterable administrator view for sign-ins, queries, Copilot
  tool results, exports, and audit access.

### Added

- Signed development sessions with API role checks and session-bound Copilot exports.

### Performance

- Record full-register API timings, production JavaScript sizes and draft map and table budgets.

### Tests

- Verify export-link expiry at the cutoff and document browser coverage and pending RBAC tests.

## [0.4.0] - 2026-11-30

### Added

- Per-peer Copilot request limits, tool completion logs, and release checks for result caps
  and read-only database privileges.

- Six offline Copilot golden prompts reconciled against synthetic PostGIS and KPI checks.

- Optional validated map snapshots in standalone PDF reports, with explicit demo labels.

- Combined executive PDF for equipment condition and feeder-pillar metering coverage.

- Standalone Reports workspace for governed Excel and PDF downloads without a model call.

- Private Copilot executive PDFs with evidence, grouped counts and snapshot-date footers.

- Private Copilot Excel reports with snapshot, filter and coverage notes and expiring downloads.

- Copilot conversation reset and regeneration, prompt shortcuts, panel sizing and result export.

- Copilot chart rendering and a map action for highlighting loaded DSS records.

- Shared Copilot chat panel with SSE responses, stop controls and a supporting-evidence drawer.

- Governed Excel and PDF report definitions with source evidence, snapshot and coverage metadata.

- Copilot chart specifications derived from verified grouped query results.

- Governed data-quality inspection with named checks, issue counts and capped supporting IDs.

- Governed PostGIS proximity searches with WGS84 and DSS origins, radius and nearest results.

- Governed GIS map filters with bounded highlight IDs, validated bounds and mappability evidence.

- Governed `asset_query` dispatch with locally rendered results and filter and coverage evidence.

- Versioned Copilot instructions and typed SSE evidence envelopes with coverage and row caps.

- Typed Copilot query builder with V1 state scope, bounded outputs, parameter binding, and
  a separate read-only role and statement timeout.

- Opt-in Copilot development SSE with a Responses client, bounded browser conversations and
  offline fake-provider tests.

## [0.3.0] - 2026-11-30

### Changed

- Reuse the loaded DSS layer on short pans and zooms, with viewport counts calculated from the
  complete buffered result.

### Added

- Populated-map Chromium coverage for cluster zoom, filters, asset details and rectangle selection.
- Phase 3 validation notes with local map query timings and remaining release checks.

- Full-screen map workspace and PNG snapshots with map attribution and a warning for demo overlays.

- Configurable ArcGIS Enterprise gateway and a documented FeatureServer adapter interface.

- A seeded, opt-in demo feeder and connectivity overlay served separately from DSS data.

- Click-to-measure geodesic distance and a filter-aware PostGIS radius search for nearby DSS.

- Map asset details with exact register links, two-corner rectangle selection and zoom to results.

- Map workspace filters, DSS visibility and opacity controls, and an operating-status legend.

- Viewport-scoped DSS GeoJSON with coordinate coverage and an ArcGIS layer clustered by proximity
  and styled by operating status.

- Phase 3 ArcGIS map foundation with client-only SDK lifecycle, three-state initial extent,
  authenticated-basemap configuration, and a GeoJSON-first `MapDataSource` abstraction.
- ADR 002 documenting Esri licensing, authentication, screenshot behavior and the explicit denial
  of a transitive usage-statistics install script.

## [0.2.0] - 2026-11-23

### Added

- Phase 2 command-centre design tokens, persisted dark/light themes, industrial typography,
  reduced-motion-aware reveals, and shared Nigerian-locale data formatters.
- Persistent responsive application shell with collapsible navigation, route-aware breadcrumbs,
  keyboard command palette, all seven workspace routes, and accessible view states.
- URL-synchronized geographic, operational-hierarchy, classification, voltage, and feeder-pillar
  metering filters shared across the Command Centre, Asset Register, and Metering workspaces.
- Evidence-backed Executive Command Centre with documented KPI cards, explicit coverage badges,
  ECharts comparisons, exact recorded-rating distribution, feeder analytics, and cross-filtering.
- Server-paginated and virtualized Asset Register with search, sorting, column visibility,
  filter-respecting CSV export, and row-traceable detail drawers with data-quality evidence.
- Metering and Infrastructure analytics with metered/unmetered/unknown comparisons, high-side
  voltage, exact recorded ratings, regional breakdowns, coverage, and explicit guardrails.
- Filter-aware Data Quality summary and issue drill-down with severity/rule selection and exact
  links to batch/source-row-traced Asset Register details.
- Phase 2 state and accessibility hardening: skip navigation, global focus visibility, focus
  restoration, zero-scope empty states, reduced-motion verification, and semantic state tests.
- Automated dark/light WCAG A+AA browser audits and recorded production Lighthouse results.

### Changed

- Batched filtered CSV streaming to preserve filter fidelity while avoiding per-record response
  overhead at full register scale.

## [0.1.0] - 2026-11-22

### Added

- Isolated monorepo with private-data and secret ignore rules.
- Digest-pinned PostGIS 3.7, Python 3.12, uv, and Node.js development containers.
- Typed FastAPI health service with validated settings, request IDs, and JSON logging.
- Strict Next.js App Router placeholder with Tailwind and shadcn/ui initialization.
- Ruff, mypy, pytest, ESLint, Prettier, Vitest, and Playwright quality gates.
- Pre-commit privacy enforcement and fixtures-only CI workflow.
- Architecture decision record and Phase 0 documentation baseline.
- Privacy-safe workbook profiler, generated aggregate data dictionary, and draft column map.
- Owner-approved missing-value, classification, hierarchy, coordinate, and scope rules.
- PostGIS schema and Alembic migration for raw staging, cleaned DSS assets, ingest batches, and
  named data-quality issues.
- Hash-idempotent Polars/FastExcel ingest with raw-value traceability and synthetic known-answer
  tests.
- Documented KPI service with coverage for status, condition, feeder-pillar metering, voltage, and
  provisional recorded rating.
- Read-only `/api/v1` metadata, KPI, asset, data-quality, and filter endpoints with generated
  TypeScript contracts.
- Fixtures-only PostGIS CI integration test covering migration and two-run ingest idempotency.
