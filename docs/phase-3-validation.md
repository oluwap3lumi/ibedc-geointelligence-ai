# Phase 3 validation

Local validation on 29–30 November 2026 used the 30 October 2026 snapshot. Only aggregate
results from the private register are recorded here.

| Exit item | Evidence |
| --- | --- |
| Valid workbook coordinates and counted exclusions | Verified at the query boundary. The all-scope map and register matched at 18,724 records. The map returned 18,652 WGS84 points and excluded 72 records without valid geometry. |
| Clustering and responsiveness at register scale | Verified for a sampled short pan after buffering. Local Chromium retained the clustered layer at full scale and updated the viewport count with zero new map requests. Cold loading and pans outside the buffer remain performance risks. |
| Demo labelling and exclusion from factual outputs | Verified by the deterministic overlay contract test, Chromium toggle and legend test, and inspection of the separate operational query paths. The demo popup's rendered appearance remains unverified. |
| Selection stats agree with map API and register | Verified for sampled cases. The Oyo map and register totals both returned 7,395, of which 7,377 were mappable. The real-data browser selected 1,170 rows in a rectangle, matching the API for the same bounds. Chromium also verified synthetic filter changes, cluster zoom and the exact register link. |
| Enterprise gateway and adapter | Verified by the owner's confirmation that the configured sidebar link opens the live portal. Chromium verified new-tab navigation with a synthetic portal, and ADR 002 documents the adapter contract. |

## Local map query timings

Twenty sequential calls per case used the full local PostGIS snapshot with the browser's
20,000-point limit. Timings include response model construction and JSON serialization.
The workstation was also running browser tests. Byte counts are uncompressed. These results
do not include HTTP transport, clustering or browser interaction.

| Scope | Points returned | JSON bytes | Median | p95 |
| --- | ---: | ---: | ---: | ---: |
| Three states, broad extent | 18,652 | 5,953,340 | 1,074.5 ms | 7,191.5 ms |
| Oyo, broad extent | 7,377 | 2,336,066 | 352.65 ms | 412.9 ms |
| Three states, sample viewport | 5,560 | 1,760,159 | 284.25 ms | 455.2 ms |

## Local browser check

One keyless Chromium run used loopback Next.js development and FastAPI servers with software
WebGL. Cold navigation to a ready layer took 60.45 seconds for 18,640 points, including
development compilation. One pan to a ready layer took 12.17 seconds for 18,639 points.
Neither response was truncated. These are single-run measurements rather than production timings.

Ruff lint and format, mypy, 24 backend tests, Prettier, ESLint, TypeScript, 25 frontend unit tests,
three Chromium tests and the production build passed.

### Buffered-layer follow-up

The map now fetches a bounded buffer around the viewport. It reuses a complete response for
contained pans and zooms, and counts visible points from the underlying coordinates. Filter
changes invalidate the buffer. If the buffered response is truncated, the map retries with
the exact viewport and does not cache a truncated result.

In a second local browser run, navigation to 18,640 visible points took 29.73 seconds.
The same short pan updated the visible count to 18,639 in 648 ms from mouse release, with
zero additional map requests. The baseline pan timing started before the drag, so the two
elapsed times have different start points. Pans outside the buffer still fetch and rebuild the
layer and were not benchmarked in this follow-up.

Follow-up checks passed formatting, lint, type checking, 27 frontend unit tests and three
Chromium tests. The light-theme reload exposed an existing hydration warning in the theme
button. The audit and theme persistence assertions passed after React recovered.

The approved portal destination was configured in the ignored local web environment on
30 November 2026. DNS resolved, but a 20-second HTTPS request from the development workstation
timed out before receiving an HTTP response.

The buffered-map production build passed. In local Chromium, its sidebar rendered the approved
gateway URL with the expected new-tab and referrer attributes. A second direct probe timed out
before establishing TCP or TLS from the development workstation. The owner subsequently
confirmed that the live portal opens from the sidebar, satisfying the gateway exit check.
