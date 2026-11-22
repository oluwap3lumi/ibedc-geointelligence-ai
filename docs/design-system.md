# Design system

Status: Phase 2 foundation implemented on 22 November 2026.

## Direction

**Premium Utility Intelligence Command Centre** uses an industrial control-room visual language:
deep navy work surfaces, electric-blue operational focus, teal evidence accents, a restrained
technical grid, and condensed display typography. Dark is the default; light is fully tokenized.

## Typography

- **Headings:** Barlow Condensed, weights 500–700.
- **Interface and data:** IBM Plex Sans variable.
- Fonts are loaded with `next/font`, self-hosted by Next.js, and exposed as CSS variables.

## Semantic tokens

Both themes define paired semantic surfaces and foregrounds for background, card, popover,
primary, secondary, muted, accent, sidebar, success, warning, danger, borders, inputs, and focus
rings. Components consume semantic names rather than fixed colours.

The six chart tokens follow a colour-blind-conscious order: blue, teal, amber, violet, green, red.
Charts must additionally use labels, shapes, or patterns when colour alone would carry meaning.

## Theme behavior

- Default: dark.
- Preference key: `ibedc-theme` in local storage.
- An inline pre-hydration script applies the selected root class to avoid a theme flash.
- `ThemeProvider` uses the document root as an external store; only the toggle is client-side.

## Motion

The standard reveal is an opacity plus 16-pixel vertical transition, 240 ms maximum. Motion uses
the installed Framer Motion API and `useReducedMotion`; global CSS also collapses animation and
transition duration under `prefers-reduced-motion: reduce`.

## Accessibility contract

- Visible keyboard focus uses the semantic ring token.
- Icon-only actions require an accessible name and title.
- Success, warning, danger, coverage, and demo states require text labels in addition to colour.
- All future data views require loading, empty, error, and retry states.
- Data formatting uses `en-NG`; partial metrics show `used of eligible records`.
- Provisional rating values must say `probable MVA` until the unit is confirmed.

## Application shell

The responsive shell preserves its desktop sidebar preference under
`ibedc-sidebar-collapsed`. Mobile navigation uses a dismissible overlay. The top bar identifies
the active workspace and exposes theme and command controls. `Ctrl-K`/`Cmd-K` opens the pinned
`cmdk` palette for route navigation, prepared asset searches, and common-question shortcuts.

Route content remains server-rendered by default. Only pathname-aware shell interactions and the
palette are client components. Shared loading, empty, and retryable error states provide live
status semantics and preserve reduced-motion behavior.

## Shared filters

The Command Centre, Asset Register, and Metering routes share allowlisted URL parameters so deep
links and navigation retain the active scope. State is visually and semantically separated as a
geographic attribute; it is never presented as Region's parent. The operational cascade is
Region → Business Hub → Feeder. Changing a scoping choice clears incompatible descendants.

Choices come from the read-only `/api/v1/filters/options` contract. The endpoint scopes feeders
by the selected hub and returns recorded classification values; frontend source does not invent
production options. Loading and service-error messages remain visible without discarding valid
filters already present in the URL.

## Dashboard charts

Dashboard figures use the tree-shakeable Apache ECharts core with the SVG renderer, explicit-size
containers, `ResizeObserver`, and instance disposal on unmount. Chart colours come from semantic
theme tokens, while labels, legends, and accessible chart descriptions prevent colour-only
communication. Condition always renders good, bad, and unknown buckets—even when one count is
zero. Clicking a categorical condition, status, or metering segment applies the shared URL filter.

Every partial metric displays the API-provided used/eligible coverage. Exact recorded transformer
ratings are neither binned nor converted and retain the “probable MVA—unit unconfirmed” caveat.

## Asset register

The register uses TanStack Query for request ownership, TanStack Table for the visibility-aware
column model, manual API sorting/pagination, and TanStack Virtual for bounded row rendering. The
server remains authoritative for the filtered total and ordering; changing search, sort, page
size, or shared scope starts from page one where appropriate.

Detail drawers use the cleaned row's unique numeric identity, ingest batch, and source row so
duplicate asset IDs are never silently collapsed. Named quality flags are joined on that same
traceability pair. The Phase 2 mini-map is explicitly a placeholder and never plots fabricated
coordinates. Filtered CSV streams directly from the read-only query and neutralizes spreadsheet
formula prefixes.

## Metering and infrastructure analytics

Metering always means the recorded feeder-pillar installation status, never customer metering.
Cards and charts preserve metered, unmetered, and unknown classifications and display classified
coverage. State and Region comparisons stack all three buckets so unknown records cannot be
mistaken for metered infrastructure.

Infrastructure views are limited to the approved high-side voltage and exact recorded-rating
fields. Transformer loading, inferred ownership, manufacture/installation years, and unconfirmed
unit-based calculations remain explicitly excluded.

## Data Quality workspace

Quality summaries and issue pages reuse the shared allowlisted asset filters. Severity cards and
named-rule chips filter a bounded server-side issue table containing normalized context and rule
metadata only. Each issue links to the unique cleaned row identity in the Asset Register; the
detail drawer then shows its ingest batch, source row, and row-specific validation evidence.

## View-state and keyboard contract

Every data-backed Phase 2 workspace uses the shared live loading state, meaningful empty state,
and retryable error state. Zero-record dashboard and metering scopes render guidance instead of
empty charts. A skip link targets the main workspace, all native interactive elements receive a
visible semantic focus ring, Escape closes mobile navigation and drawers, and drawer focus returns
to its opener. Global reduced-motion CSS collapses animation and transition timing; animated KPI
values also respect the browser preference.
