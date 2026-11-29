# Data-quality rules

Map coordinate coverage uses the active asset filters. A validated PostGIS point makes a record
mappable. Records without one remain in the register. The viewport count includes only mappable
points intersecting the requested WGS84 extent. The browser requests up to 20,000 points per
viewport and discloses truncation when additional points match.

Status: Phase 1 business rules approved on 21 November 2026. Rules retain raw values and
produce cleaned values or issues; they never silently delete source records.

## Missing and not-applicable values

Case-insensitive missing tokens are empty/whitespace, `N/A`, `NA`, `-`, `--`, `NULL`, `NUL`,
`NIL`, `NILL`, `NOT AVAILABLE`, `UNKNOWN`, `NOT KNOWN`, and `NOT YET`.
`NOT APPLICABLE` is retained as the explicit `not_applicable` value.

Zero is missing only for `left`, `top`, `image_x`, `image_y`, `dss_no_load_loss`,
`dss_load_loss`, `dss_impedance`, `dss_manufacture_year`, and `dss_installation_year`.
Zero remains valid for counts and individual phase readings. Every cleaned field retains access
to its raw source value in staging.

## Geographic validation

- Only `latitude` and source `Longtitude` (canonical `longitude`) can create geometry.
- `left`, `top`, `image_x`, and `image_y` are survey/image-canvas positions and never map data.
- Coordinates must coerce to finite numbers, must not be `(0,0)`, and must fall within the
  approximate Nigeria box latitude 4–14 and longitude 2.5–15.
- Detect a plausible latitude/longitude swap and report it; do not silently swap without an
  issue record.
- Invalid points stay in `asset_dss`, have null geometry, and are excluded from maps.
- State-boundary validation remains pending an authoritative boundary dataset.

## Classification rules

| Rule ID | Severity | Rule |
|---|---|---|
| `status_invalid` | error | Status must normalize to `active` or `inactive`; `IN-ACTIVE` maps to inactive. |
| `condition_unknown` | warning | `GOOD`, `OK`, `OKAY`, and `GOD` map to good; `BAD` maps to bad; everything else maps to unknown. |
| `condition_shifted_entry` | error | Values resembling unrelated equipment descriptions in condition are shifted-entry defects. |
| `metering_unknown` | warning | `METERED` maps to metered; `UNMETERED`/`NOT METERED` to unmetered; `YES` to unknown. |
| `metering_number_conflict` | warning | An unmetered feeder pillar with a cleaned meter number is inconsistent; the number never overrides classification. |
| `voltage_unknown` | error | Parse the leading high-side number from voltage ratio; only 11 and 33 kV are recognized. |
| `voltage_asset_type_mismatch` | warning | Clean voltage ratio disagrees with the voltage encoded in Asset Type. |
| `state_corrected` | info | `OSOGBO` normalizes to `OSUN`; raw value and correction are retained. |
| `region_normalized` | info | Region is uppercased and a trailing `REGION` is stripped; distinct regions are not merged. |

Condition dashboards must always show good, bad, and unknown. A good/bad-only split is
prohibited because unknown coverage is material.

## Relationship integrity

- Operational hierarchy is Region → Business Hub → Feeder → DSS. State is an independent
  geographic attribute/filter and is never inferred as Region's parent.
- `dss_parent` is a raw external reference only. It is not used in joins or hierarchy.
- A feeder name without feeder ID is retained and flagged `feeder_id_missing`.
- A feeder ID mapped to multiple names is flagged `feeder_id_name_conflict`; a name mapped to
  multiple IDs is flagged `feeder_name_id_conflict`. `TMP` IDs remain valid but receive
  `feeder_temporary_id` informational issues.
- Business-hub IDs are text. Values that look like hub names in the ID field receive
  `hub_id_invalid`; ID/name many-to-many inconsistencies receive `hub_mapping_conflict`.
- Duplicate asset IDs are reported as `duplicate_asset_id` and never silently merged/dropped.

## Coverage and excluded analytics

- `dss_percentage_loading` is excluded from analytics because approximately 99% is missing.
- Capture/sync fields contain time-of-day fractions with the date lost and cannot support
  freshness analysis. The snapshot date is 30 October 2026.
- Queried/verified workflow fields are retained but excluded from KPIs.
- `dss_owner` is shown as **Owner/site label (as recorded)** and has no ownership KPI.
- Rating is probably MVA; earth resistance probably ohms. These and all loss, impedance,
  phase-reading, and percent units remain unconfirmed and must be labelled accordingly.

## V1 scope

All source states are staged. Cleaned V1 API views include only Oyo, Ogun, and Kwara through
configuration. Osun and other states are retained, not deleted. Every reconciliation reports
both all-state and V1-scope counts.
