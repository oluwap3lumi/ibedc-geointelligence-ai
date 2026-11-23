# Phase 2 validation

Status: ready within reviewed scope. Validated 23 November 2026 against the local PostGIS
snapshot dated 30 October 2026. No private row values were copied into this document.

## Exit checklist

| Requirement | Result | Evidence |
|---|---|---|
| KPI cards match the API and definitions; partial coverage is visible | Verified | Dashboard cards bind directly to `/api/v1/kpis`; fixture contract and component tests passed. Status, condition, feeder-pillar metering, voltage and provisional recorded-rating labels follow `kpi-definitions.md`. Coverage badges are rendered when coverage is below 100%. |
| Filters cascade, persist in the URL and support deep links | Verified | Playwright exercised State → Region → Business Hub → Feeder, asserted each URL transition, and carried the filter state from the Command Centre to the Asset Register. |
| Register handles full scale with server pagination; CSV respects filters | Verified | Real database contains 22,502 cleaned records and 18,724 V1-scoped records. A 50-row asset page had p95 89.0 ms over 25 calls. A parsed `state=KWARA` CSV contained 3,545 records, exactly matching the filtered API total, and downloaded in 0.61 s after chunk batching. |
| Dark and light contrast; keyboard navigation | Verified | Automated axe-core WCAG 2.0/2.1 A+AA audits returned zero violations in both themes. Playwright verified skip navigation, sidebar navigation, Ctrl+K palette operation, table sorting, drawer focus restoration and theme switching. |
| Lighthouse desktop results recorded | Verified | See the production-build measurement below. |

## Population reconciliation

| Measure | Count |
|---|---:|
| Cleaned DSS records, all imported states | 22,502 |
| V1 records exposed for Oyo, Ogun and Kwara | 18,724 |
| V1 data-quality issues | 45,056 |
| Completed ingest batches | 1 |
| Database migration | `20261121_0001` |

The KPI total and Asset Register total both returned 18,724 for the unfiltered V1 scope.
The real database was queried only for aggregate validation and bounded API behavior; no row-level
content was printed or retained.

## Real API response times

Twenty-five sequential loopback requests were measured per endpoint against the full local
PostGIS snapshot. Values are milliseconds. These are developer-machine measurements, not a
production load test.

| Endpoint | p50 | p95 | Maximum |
|---|---:|---:|---:|
| `/api/v1/meta` | 45.9 | 74.3 | 633.1 |
| `/api/v1/kpis` | 116.9 | 161.5 | 665.3 |
| `/api/v1/dashboard/breakdowns` | 135.6 | 155.3 | 172.8 |
| `/api/v1/assets?page=1&page_size=50` | 74.6 | 89.0 | 116.3 |
| `/api/v1/data-quality/summary` | 79.3 | 101.8 | 142.2 |
| `/api/v1/data-quality/issues?page=1&page_size=50` | 131.6 | 174.9 | 210.2 |
| `/api/v1/filters/options` | 161.8 | 186.6 | 204.7 |

The isolated PostGIS integration database was migrated from zero and the two-run synthetic ingest
idempotency test passed. The dedicated test database was removed afterward; the real database was
not modified.

## Lighthouse desktop

Lighthouse 13.6.0 audited the optimized Next.js production build while it consumed the local
real-data API.

| Category or metric | Result |
|---|---:|
| Performance | 95 / 100 |
| Accessibility | 100 / 100 |
| First Contentful Paint | 227 ms |
| Largest Contentful Paint | 1,001 ms |
| Speed Index | 856 ms |
| Total Blocking Time | 68 ms |
| Cumulative Layout Shift | 0.110 |

## Quality matrix

- Privacy guard: passed; two checker tests passed.
- Backend: Ruff lint and format passed; strict mypy passed; 20 ordinary tests passed. The
  PostGIS-only test is skipped without `TEST_DATABASE_URL` in the ordinary run and passed
  separately against the migrated isolated database (1 passed).
- Frontend: dependency audit found zero vulnerabilities; Prettier, ESLint and TypeScript passed;
  14 Vitest tests passed; optimized build passed; Playwright plus both axe audits passed.

## Known limitations

- Recorded transformer rating remains explicitly labelled probable MVA, unit unconfirmed.
- Owner/site values are not treated as ownership, so no ownership KPI is presented.
- Installation-year and loading analytics remain excluded because the source values are sentinel-
  heavy or too sparse. This is an intentional data-governance decision, not a missing Phase 2
  calculation.
- Lighthouse and API timings are single-machine loopback measurements. Multi-user load testing,
  production observability and performance budgets belong to Phase 5.
- Browser smoke coverage is Chromium desktop. Broader cross-browser and tablet regression remains
  Phase 5 work.
