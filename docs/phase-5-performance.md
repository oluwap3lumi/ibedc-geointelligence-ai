# Phase 5 performance baseline

Measured on 1 December 2026 on the local Windows workstation against the 30 October 2026
PostGIS snapshot. The database held 22,502 cleaned rows, including 18,724 V1 rows and 18,652
V1 rows with geometry. Only aggregate timings, counts and byte sizes were retained.

## API

FastAPI TestClient ran in-process against local Docker PostGIS. Each path received three warm-up
calls, 25 serial calls and 24 calls with four workers. The p95 uses nearest rank. Timings include
query execution and response serialization. HTTP transport, network compression and rendering
are outside this sample. The four-worker runs exercise bursts on one endpoint at a time.

| Path | Serial p50 | Serial p95 | Four-worker p50 | Four-worker p95 | Response bytes |
| --- | ---: | ---: | ---: | ---: | ---: |
| KPI snapshot | 151 ms | 229 ms | 214 ms | 285 ms | 1,207 |
| Dashboard breakdowns | 161 ms | 215 ms | 243 ms | 420 ms | 4,021 |
| Register, first 50 rows | 88 ms | 109 ms | 95 ms | 141 ms | 21,121 |
| Map, sample viewport | 449 ms | 557 ms | 1,456 ms | 1,677 ms | 2,586,461 |
| Map, broad extent | 1,022 ms | 1,214 ms | 4,066 ms | 5,394 ms | 5,947,841 |

The viewport was 3°–4.2° E and 7°–8° N. The broad extent was 2.5°–6.8° E and
6°–10.5° N. Both requested up to 20,000 points.

The state-grouped Copilot asset-count statement took 4.5 ms p50 and 6.4 ms p95 over 25
warm serial calls in an explicit read-only transaction with a three-second statement timeout.
The full-register database lacks the dedicated reader's grants, so the measurement covers
statement execution and result transfer on one pooled connection. Copilot runner permission
checks, envelope assembly, SSE, other tools and live provider latency remain unmeasured at
full scale. The role and governed dispatch are exercised by synthetic tests.

## Browser JavaScript

The production build from Phase 4 used Next.js 16.4.6. Sizes below sum the unique external
JavaScript script tags in the prerendered HTML. Each file was gzipped independently at level 6.
The values exclude CSS, inline scripts, fonts, and chunks loaded on demand.

| Route | JS files | Raw bytes | Gzip bytes |
| --- | ---: | ---: | ---: |
| Dashboard | 14 | 1,301,862 | 428,953 |
| Register | 15 | 1,377,687 | 452,767 |
| Map | 15 | 1,323,203 | 436,424 |
| Copilot | 13 | 1,283,291 | 423,125 |
| Data Quality | 14 | 1,306,266 | 430,545 |
| Metering | 14 | 1,308,468 | 431,343 |
| Reports | 14 | 1,293,973 | 426,997 |

Thirteen files are shared by all routes and account for 423,125 gzip bytes. The static chunks
directory has 4,030 emitted JavaScript files totalling 137,820,746 raw bytes, including files
that individual routes may never load. A production browser network trace is still needed to
measure route transfer and on-demand ArcGIS payloads.

## Proposed budgets and follow-up

| Measurement | Draft target | Local result |
| --- | ---: | --- |
| Dashboard endpoint p95, four workers | ≤ 500 ms | Met |
| Register API p95, first 50 rows, four workers | ≤ 200 ms | Met |
| Map viewport API p95, four workers | ≤ 1,000 ms | Missed at 1,677 ms |
| Broad map API p95, four workers | ≤ 2,500 ms | Missed at 5,394 ms |
| Cached short map pan to updated count | ≤ 1,000 ms | One Phase 3 sample measured 648 ms. Current p95 remains unverified. |
| Register filter change to rendered rows | ≤ 1,000 ms | Browser timing remains unverified. |

Profile PostGIS execution, feature assembly and JSON serialization separately before choosing
an index or materialized view. For each viewport, measure point count and payload size alongside
latency. Evaluate compact features or zoom-dependent aggregation for broad views and preserve
the existing valid-coordinate counts and real DSS points. Verify the benefit with the same four-
worker workloads and a production browser trace. Trace the shared initial chunks before choosing
which imports to defer. The draft budgets need confirmation against the deployment environment.
