# Phase 1 handoff

Date: 22 November 2026  
Release: `v0.1.0`  
Snapshot: 30 October 2026

## Exit checklist

| BUILD_PLAN.md requirement | Status | Verification |
|---|---|---|
| Data dictionary and column map reviewed | **Verified** | Owner decisions are encoded in `column_map.yaml`, `data-dictionary.md`, and `data-quality-rules.md`. |
| Real ingest reconciles and rerun creates no duplicates | **Verified** | First run: 22,502 staged and 22,502 cleaned. Immediate same-hash rerun returned the same batch with `reused=true`; table counts stayed 22,502. |
| KPIs documented and independently checked | **Verified** | Six metrics are documented. Direct openpyxl calculations exactly matched the database KPI service for total, status, condition, feeder-pillar metering, voltage, and rating. |
| Invalid coordinates retained but excluded from geometry | **Verified** | 77 records have coordinate errors; all remain in `asset_dss`. Geometry exists for 22,425 of 22,502 records. |
| pytest green on fixtures | **Verified** | 19 tests pass with local PostGIS integration enabled; CI provisions PostGIS and has no private workbook access. |
| No real data in repository | **Verified** | Privacy checker passes; workbook is ignored; tracked fixture is generated and synthetic. Git diff/history spot checks found no workbook or row extracts. |

## Reconciliation

| Measure | All staged states | V1 scope (Oyo, Ogun, Kwara) |
|---|---:|---:|
| Source/staged rows | 22,502 | n/a |
| Cleaned register rows | 22,502 | 18,724 (83.21%) |
| Rows with valid geometry | 22,425 | 18,652 |
| Rows excluded from geometry | 77 | 72 |
| Rows with at least one error-severity issue | 79 | available through DQ API |
| Duplicate asset-ID groups | 0 | 0 |

The 79 invalid rows comprise 77 coordinate-error rows and two shifted condition entries. Records
are not deleted; `invalid` means at least one error-severity issue, not exclusion from the register.

### Coordinate errors

| Rule | Count |
|---|---:|
| Non-numeric/missing coordinate | 33 |
| Outside Nigeria bounds | 16 |
| Plausibly swapped latitude/longitude | 28 |
| **Total** | **77** |

## KPI verification and coverage (V1 scope)

| KPI | Result | Coverage |
|---|---|---:|
| Total DSS records | 18,724 | 18,724/18,724 (100%) |
| Status | Active 16,460; inactive 2,264 | 18,724/18,724 (100%) |
| Condition | Good 13,805; bad 503; unknown 4,416 | 14,308/18,724 classified (76.42%) |
| Feeder pillar metered | Metered 14,755; unmetered 3,963; unknown 6 | 18,718/18,724 classified (99.97%) |
| High-side voltage | 11 kV 10,130; 33 kV 8,594 | 18,724/18,724 (100%) |
| Recorded transformer rating | 5,873.276 probable MVA | 18,724/18,724; unit unconfirmed |

Rating is deliberately labelled provisional. Ownership and loading KPIs are not implemented.

## Data-quality findings

Selected all-state findings:

- condition unknown: 5,166 records;
- feeder name without ID: 13 records;
- voltage ratio versus Asset Type disagreement: 4 records;
- unmetered with retained meter number: 135 records after applying every approved missing token;
- TMP-prefixed feeder IDs: 6,507 records;
- region normalization: 25 records; state correction: 4 records;
- feeder mapping conflicts: 18 IDs map to multiple cleaned names and 4 names map to multiple
  cleaned IDs;
- hub mapping conflicts: 25 cleaned IDs map to multiple names and 22 cleaned names map to multiple
  IDs.

## Known issues and reconciliation differences

1. Owner-supplied exploratory counts reported 301 unmetered records with meter numbers. Applying
   the complete approved missing list (`NULL`, `NIL`, `NILL`, `NUL`, `-`, and blank included)
   leaves 135 retained meter numbers. The pipeline result is used, and the difference remains
   documented for IBEDC review.
2. Owner-supplied mapping counts were 24/5 for feeder ID/name conflicts and 28/23 for hub
   conflicts. Exact cleaned-value aggregation yields 18/4 and 25/22. Raw, blank-only, approved-
   missing, and case-folded feeder checks did not reproduce 24/5. A feeder and hub master list is
   still required.
3. `DSS_Rating` is probably MVA, and `DSS_Omage` probably earth resistance in ohms, but units are
   not confirmed. Loss, impedance, phase, and percent fields remain unitless in the product.
4. State-boundary checks are not verified because no authoritative boundary dataset is included.
5. Loading is excluded from analytics because approximately 99% is missing.
6. Capture/sync values cannot establish freshness because the date component was lost.
7. `DSS_Parent` remains an external raw reference and is not used for hierarchy or joins.

## Phase 2 plan (not started)

1. Implement design tokens, dark/light themes, accessible app shell, and route-level loading/error
   states.
2. Build URL-synchronized filters that respect Region → Business Hub → Feeder → DSS while State
   remains independent.
3. Bind executive cards and charts only to the documented KPI API, including coverage badges and
   the mandatory condition-unknown bucket.
4. Build the server-paginated asset register and detail drawer from generated API types.
5. Add metering and data-quality views, excluding ownership/loading conclusions.
6. Verify keyboard access, WCAG AA contrast, tablet behavior, API/table performance, and recorded
   Lighthouse results before the Phase 2 exit review.

Phase 2 requires explicit owner approval before work begins.
