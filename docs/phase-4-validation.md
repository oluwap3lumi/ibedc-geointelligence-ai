# Phase 4 validation

| Exit gate | Verification on synthetic data |
| --- | --- |
| Six golden prompts | A scripted provider drove the real tool dispatch against synthetic PostGIS. Independent register, spatial, issue and KPI queries checked counts, IDs, grouped ratings and report coverage. See [AI tools](ai-tools.md). |
| Evidence and coverage | API tests checked typed evidence, exact rendered figures, scoped totals, coverage and the output cap. Chromium checked the evidence drawer and supporting records. |
| Chat charts and map | Chromium rendered the governed chart payload and applied a map action to highlight loaded DSS points. |
| PDF and Excel | API tests reopened Excel with openpyxl and inspected PDF content for filters, snapshot and coverage. The Windows PDF engine opened and rendered all three pages of a synthetic report. A separate PDF test verified an embedded snapshot and its demo warning. |
| Read-only and negative cases | Tests checked effective database privileges, rejected raw SQL and unknown fields and operators, exercised write intent, kept instruction-like record text out of provider input, enforced the 50-row cap, and returned 429 when a peer changed cookies to continue sending requests. |
| Offline CI | The workflow uses a synthetic database and browser fixtures with a scripted provider in API tests. An optional local live smoke procedure is in [AI tools](ai-tools.md). |

Local verification passed 55 API tests, 32 frontend unit tests and six Chromium smoke tests.
The unit suite used two workers and the browser suite used one worker. Route assertions used
longer deadlines for cold Next.js compilation. Formatting, lint, API and frontend type checks,
and the Next.js production build also passed.

Phase 4 verification covers the development workflow. Live provider behavior and production
identity-based limits require separate verification. The development limiter shares a quota
across browsers with the same peer address and resets with each API process. Production auth,
RBAC, export cleanup and multi-instance rate limiting remain deployment work.

Reports export governed summaries with coverage. Chart and map evidence is bounded, and map
highlighting applies to DSS points loaded in the current view. Recorded rating units remain
unconfirmed. The proximity tool supports point and DSS origins. Authoritative hub coordinates
are still needed for hub origins.

Chromium reported a hydration mismatch in the theme toggle when reloading with a saved light
theme. ArcGIS reported that the demo layer dropped the boolean `is_demo` field during type
inference. The map obtains its visible demo label from the layer configuration.
