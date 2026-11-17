# BUILD_PLAN.md — IBEDC GeoIntelligence AI V1

Companion to `AGENTS.md`. Follows the project roadmap: **Phase 0 (setup) + five phases**. Each phase ends with a demoable slice, an exit checklist and a tag. Do not start a phase until the previous exit checklist is green and I approve.

| Phase | Theme | Demo at the end | Tag |
|---|---|---|---|
| 0 | Repo, environment, guardrails | `docker compose up` runs empty api+web+db | — |
| 1 | Data Foundation | Real workbook ingested, profiled, validated; KPIs defined and served by API | `v0.1.0` |
| 2 | Premium Dashboard | Executive Command Centre, filters, asset register, theme, command palette | `v0.2.0` |
| 3 | Geographic Intelligence | Oyo/Ogun/Kwara map, clustering, filters, popups, DEMO overlays, ArcGIS gateway | `v0.3.0` |
| 4 | AI Data Copilot | Six governed tools, evidence, charts, map highlighting, reports | `v0.4.0` |
| 5 | Testing & Deployment | Tests, performance, RBAC, audit, security, deploy config | `v0.5.0` |

Suggested effort: P0 1 day · P1 4–6 days · P2 5–7 days · P3 4–6 days · P4 6–9 days · P5 4–6 days.

---

## Phase 0 — Repo, environment, guardrails

**Tasks**
1. Initialise monorepo per `AGENTS.md` section 3; `.gitignore` first (must include `data/private/`, `*.xlsx`, `.env`, `exports/`).
2. `docker-compose.yml`: `postgis/postgis` image, `api`, `web`; `.env.example`; Makefile or `justfile` (`make dev`, `make test`, `make lint`).
3. Backend scaffold: FastAPI app, `/health`, config via Pydantic Settings, structured logging, ruff + mypy, pytest.
4. Frontend scaffold: Next.js + TS strict + Tailwind + shadcn/ui init, ESLint/Prettier, Vitest, Playwright installed.
5. Pre-commit hook that **blocks commits of `*.xlsx`, `data/private/**`, `.env`**; CI workflow (lint, types, tests on fixtures only).
6. ADR 001: stack confirmation. Create empty docs stubs (`data-dictionary`, `kpi-definitions`, `data-quality-rules`, `ai-tools`, `security`).

**Exit checklist**
- [ ] `docker compose up` brings up db, api (`/health` OK), web (placeholder page).
- [ ] Pre-commit blocks a test commit of a dummy `.xlsx`.
- [ ] CI green on an empty test suite; ruff/mypy/eslint/tsc clean.
- [ ] Real workbook placed in `data/private/` and confirmed ignored by git (`git status` clean).

---

## Phase 1 — Data Foundation (`v0.1.0`)

**Goal:** Trustworthy, documented, reproducible data layer. Nothing visual yet beyond API JSON.

**Tasks**
1. **Profile the workbook** (`scripts/profile_workbook.py`): all sheets, all 77 headers, dtype, null %, placeholder %, distinct count, value patterns. Output `docs/data-dictionary.md` **without row-level sensitive content**. Report back and **pause for my review of the column map and business definitions** (what is "inactive", "bad condition", "metered", voltage level, ownership, feeder fields).
2. **Column map** (`column_map.yaml`): raw header → canonical field, type, allowed values, placeholder rules. Reviewed and approved by me.
3. **Schema + migrations:** `staging_dss_raw`, `asset_dss` (cleaned, with `geom`, raw lat/lon, `source_row`, `ingest_batch_id`), `ingest_batch`, `data_quality_issue`, lookup tables as needed. PostGIS extension, GiST index on geometry, indexes on state/region/hub/feeder/status/condition.
4. **Ingest pipeline** (Polars): read → stage → normalise (trim, case, placeholders→null, numeric coercion, state-name standardisation) → validate → load. Idempotent via file hash + batch id. CLI: `python -m scripts.ingest --file ...`.
5. **Validation rules** (documented in `data-quality-rules.md`): coordinate validity (numeric, Nigeria bbox, (0,0), swapped lat/lon), duplicate asset IDs, missing mandatory fields, inconsistent classifications, incomplete survey records. Each issue stored in `data_quality_issue` with rule id, severity, record reference.
6. **Geographic scope flag:** all states staged; V1 views/queries restricted to Oyo, Ogun, Kwara via config.
7. **KPI definitions + SQL views/services:** write `kpi-definitions.md` first, then implement: total DSS, by status, by condition, installed capacity (kVA/MVA) by state/region/hub, metered vs unmetered, voltage-level split, ownership split, data coverage per KPI. Loading analysis exposes coverage (N of M) only.
8. **Synthetic fixtures** (`data/fixtures/`): ~300 rows, same schema, seeded defects with known counts (duplicates, bad coords, swapped coords, placeholders, missing fields) + generator script.
9. **API v1 (read-only):** `/api/v1/meta`, `/kpis`, `/assets` (paginated, filter, sort), `/assets/{id}`, `/data-quality/summary`, `/filters/options`. OpenAPI schema → TS types generation script.
10. Tests: ingest, normalisation, validators, KPI known-answer tests, idempotency.

**Exit checklist**
- [ ] Data dictionary and column map reviewed by me.
- [ ] Ingest of the real workbook completes; counts reconcile (22,502 staged; cleaned/valid/invalid breakdown documented); re-run creates no duplicates.
- [ ] All KPIs defined in docs and verified against an independent pandas/Excel check on at least 3 KPIs.
- [ ] Invalid coordinates kept in register but excluded from geometry; counts reported.
- [ ] `pytest` green on fixtures; no real data in repo (`git log -p` spot check).

---

## Phase 2 — Premium Dashboard (`v0.2.0`)

**Goal:** The "Executive Command Centre" and asset register on real data, with the full design system.

**Tasks**
1. **Design system:** tokens (navy / electric-blue / teal, light theme), typography scale, spacing, elevation; theme provider with persisted toggle; shadcn components restyled; ECharts theme from tokens; formatter library (kVA/MVA, %, thousands).
2. **App shell:** collapsible sidebar, top bar, breadcrumbs, route skeletons (`/`, `/map`, `/assets`, `/data-quality`, `/metering`, `/reports`, `/copilot`), page transitions, **command palette** (`cmdk`: navigate, search asset by ID, quick actions).
3. **Cascading filters:** state → region → hub → feeder (+ status, condition, voltage); URL-synced state; shared across dashboard, register, metering.
4. **Executive Command Centre:** animated KPI cards (with coverage badges), state/region comparison charts, transformer capacity distribution, metering performance, feeder analytics (top feeders by DSS count/unmetered), condition and status breakdowns. Cross-filtering where simple.
5. **Searchable Asset Register:** TanStack Table (server-side pagination/sort/filter, column visibility, virtualisation, CSV export), **asset detail drawer** with all key attributes, data-quality flags and (placeholder) mini-map.
6. **Metering & Infrastructure Analytics page:** metered vs unmetered, capacity, ownership, installation characteristics, regional comparison.
7. **Data Quality page:** summary cards by rule, drill-down table of issues, record links back to the register.
8. **States:** skeletons, empty, error with retry on every page; reduced-motion support.
9. Vitest for formatters/filters/chart mappers; Playwright smoke: load, filter cascade, table sort, drawer open, theme toggle.

**Exit checklist**
- [ ] All KPI cards match API/KPI docs; coverage badges shown wherever < 100%.
- [ ] Filters cascade correctly and persist in the URL; deep links work.
- [ ] Register handles 22k-scale data smoothly (server-side paging); CSV export respects filters.
- [ ] Dark + light themes pass contrast checks; keyboard navigation works for sidebar, palette, table.
- [ ] Lighthouse (desktop) performance and accessibility results recorded in `docs/`.

---

## Phase 3 — Geographic Intelligence (`v0.3.0`)

**Goal:** Full-screen map workspace for Oyo, Ogun and Kwara using real DSS coordinates.

**Tasks**
1. **Map foundation:** ArcGIS Maps SDK for JavaScript map component (client-only), basemap and API-key/authentication handled via env config (verify current licensing/key requirements in Esri docs; record decision in ADR), state-scoped initial extent, `MapDataSource` abstraction (GeoJSON now, FeatureLayer later).
2. **Real asset layer:** API endpoint returning valid-coordinate DSS as GeoJSON (viewport/state/filter scoped, compact properties); intelligent **clustering/aggregation**, symbology by status or condition, selectable via legend.
3. **Filters & layers panel:** state/region/hub/feeder/status/condition/voltage filters shared with dashboard state; layer list with toggles, opacity; legend; coverage note ("N of M assets mappable").
4. **Popups & selection:** asset popup (key fields, condition badge, link to register drawer), lasso/rectangle select with summary stats of selection, zoom-to-results.
5. **Spatial tools (non-AI):** measure distance, nearby-assets-within-radius from a clicked point (backed by the same PostGIS service the AI proximity tool will use).
6. **Demo overlays:** reproducible script `scripts/make_demo_network.py` generating clearly fake feeder routes/connectivity (`demo_*` tables, seeded). Distinct dashed styling, **DEMO DATA badge** in legend, layer list and popups; off by default; excluded from KPIs.
7. **ArcGIS Enterprise gateway:** sidebar/top-bar "Open IBEDC ArcGIS Enterprise" external link (new tab, configurable URL in env) + `ArcGISAdapter` interface stub documenting the future authenticated FeatureServer integration.
8. **Full-screen workspace mode** (hide chrome, floating panels), map snapshot helper (screenshot of current view) for Phase 4 reports.
9. Playwright: map renders, clusters expand, filter changes update points, popup opens.

**Exit checklist**
- [ ] Only real workbook coordinates are plotted; invalid coordinates excluded and counted.
- [ ] 22k-scale points render with clustering and stay responsive when panning/filtering (record measurements).
- [ ] Demo layers clearly labelled everywhere and absent from KPIs/exports.
- [ ] Map selection stats agree with the API/register for the same filter.
- [ ] Gateway link works; adapter interface documented.

---

## Phase 4 — AI Data Copilot (`v0.4.0`)

**Goal:** Conversational intelligence through six governed tools, with evidence, charts, map actions and reports.

**Tasks**
1. **Foundations:** `LLMClient` interface + OpenAI Responses implementation (verify request/response/tool-call shapes in current docs) + `FakeLLMClient`; config for model/timeouts; SSE chat endpoint; conversation store (per user, capped).
2. **Query builder** (`query_builder.py`): allowlisted tables/columns/operators/aggregations built from the column map; parameterised; read-only DB role; row/timeout caps; injection tests.
3. **Envelope schema** and evidence model (`query_spec`, `row_count`, `coverage`, `record_ids`, warnings); system prompt v1 in `ai/prompts/` (numbers from tools only, state filters, state coverage, scope guard, demo-data guard, ask clarifying question when ambiguous).
4. **Tools, one by one, each with tests and docs in `ai-tools.md`:**
   - `asset_query`, then `gis_map_filter`, `spatial_proximity`, `data_quality_inspector`, `chart_generator`, `report_builder`.
5. **Copilot UI:** floating, dockable panel on every page; streaming messages; **evidence drawer** ("How was this calculated?" + supporting records table); inline ECharts from chart specs; **"Show on map"** action that applies `map_action` and highlights assets; suggested follow-ups; example-prompt chips; copy/export result as CSV; stop/regenerate; per-conversation reset.
6. **Reporting engine:**
   - Excel (summary sheets, formatted tables, "Notes & coverage" sheet).
   - PDF (cover, KPI summary, charts, tables, DQ notes, map snapshot, snapshot-date/coverage footer). Choose PDF engine via ADR.
   - Reports use the same `services/` as the dashboard; downloads via short-lived signed links; each export audited.
   - Standalone Reports page + "executive PDF on transformer conditions and metering coverage across the three states" flow end to end.
7. **Golden prompt scenarios** (log in `docs/ai-tools.md` with expected tool sequences and results):
   1. "Show all inactive distribution substations in Ogun State."
   2. "Which feeders in Kwara have the highest number of unmetered DSS?"
   3. "Map all 11 kV distribution substations in Oyo with bad equipment conditions."
   4. "Compare installed transformer capacity across Oyo, Ogun and Kwara."
   5. "Identify DSS records with invalid coordinates, duplicate IDs or missing technical information."
   6. "Generate an executive PDF report on transformer conditions and metering coverage across the three states."
   Plus negative tests: other-state request, request for loading analysis (must show coverage limits), attempted write ("delete these records"), prompt injection inside a data field, request about demo layers.
8. **Safety verification:** attempted raw-SQL, unknown-column, write-intent, oversized-result and rate-limit tests all behave per `AGENTS.md` section 7.

**Exit checklist**
- [ ] All six golden prompts return correct answers verified against direct DB/KPI checks (record how).
- [ ] Every data answer shows evidence and coverage; numbers in text match envelopes.
- [ ] Map highlighting and chart rendering work from the chat.
- [ ] PDF and Excel reports generate, open cleanly, and state snapshot date, filters, coverage and any demo labelling.
- [ ] No write path exists (verified by DB role permissions test); injection and negative tests pass.
- [ ] No live API calls in CI; optional live smoke test documented.

---

## Phase 5 — Testing & Deployment (`v0.5.0`)

**Goal:** Production readiness for private organisational hosting.

**Tasks**
1. **Test completion:** coverage review, e2e flows for every page, RBAC matrix tests, regression suite over all golden prompts with `FakeLLMClient`.
2. **Performance:** load-test API on full dataset (dashboard, assets, map, copilot tools); add indexes/materialised views where needed; web bundle analysis; map and table performance budgets recorded.
3. **Access control:** finalise `viewer/analyst/admin`; protect exports, ingest, audit log and user admin; session/token expiry; dev-auth disabled in production config.
4. **Audit logging:** complete coverage (logins, queries, tool calls, exports, admin actions); admin audit viewer with filters; retention policy.
5. **Data protection:** secrets management, encrypted DB volumes/backups guidance, export cleanup job, redaction in logs, security headers, CORS, rate limits, dependency + container scanning in CI; `docs/security.md` with threat notes (prompt injection, data exfiltration through the LLM, export misuse).
6. **Deployment config:** production Dockerfiles, compose/Kubernetes manifests (as applicable), env templates, health/readiness checks, migrations on deploy, backup/restore runbook, ingest runbook for refreshing the snapshot, rollback notes.
7. **Docs:** README (setup, ingest, run, test), user guide (dashboard, map, copilot, reports), admin guide, known limitations (loading data coverage, demo overlays, no connectivity/outage analytics), roadmap for post-V1.
8. **Final audit:** confirm no private data in git history (scan), license/dependency check, final regression of all exit checklists, tag `v0.5.0`.

**Exit checklist**
- [ ] Clean deploy from scratch using only the runbook; ingest refresh works.
- [ ] RBAC verified for each role; audit log shows a full trail of a sample session.
- [ ] Performance budgets met or documented with remediation.
- [ ] Security checklist complete; repo scanned and free of private data.
- [ ] All phase checklists re-run; release report written (verified / unverified / limitations).

---

## Cross-cutting rules (apply to every phase)

- Plan before coding; wait for my go. Small vertical slices; commit often.
- Definitions before dashboards: KPI and DQ rules are documented first.
- Real data stays private; tests use fixtures.
- Coverage is shown wherever data is partial; demo data is always labelled and excluded from facts.
- Verify third-party APIs (ArcGIS SDK, OpenAI Responses API, Next.js, shadcn/ui, PostGIS) against docs and report what was checked.

## Risk register

| Risk | Mitigation |
|---|---|
| Misreading columns or business rules (inactive, bad condition, metered) | Profile first; column map and definitions approved by me before KPIs/AI rely on them |
| Sparse loading data leads to wrong conclusions | Coverage badges, "N of M" everywhere, AI prompt and tests enforce it |
| LLM invents numbers | Numbers only from tool envelopes; evidence drawer; tests compare text to envelopes |
| SQL injection / data exfiltration via the LLM | No raw SQL, allowlists, read-only role, row caps, audit, data treated as untrusted |
| Private dataset leaks to GitHub | Gitignore + pre-commit block + CI scan + fixtures-only tests |
| Demo overlays mistaken for real topology | `is_demo` flag, badges, excluded from KPIs/AI facts/reports |
| Map performance with 22k points | Server-side scoping, clustering, viewport queries, measured budgets |
| ArcGIS SDK licensing/basemap key surprises | Verify early in Phase 3 task 1, record ADR, keep `MapDataSource` abstraction |
| Scope creep into editing/outages/connectivity | Out-of-scope list in `AGENTS.md` section 1; ask before adding |

## Post-V1 backlog (not now)
Authenticated ArcGIS FeatureServer integration, outage history analytics, verified feeder connectivity, customer-to-DT linkage, reliable loading analytics once data exists, approved edit workflows, scheduled report delivery, additional states, mobile field view.
