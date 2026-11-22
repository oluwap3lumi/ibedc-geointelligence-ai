# KPI definitions

Status: Phase 1 definitions approved for implementation. Snapshot: 30 October 2026.

All V1 KPIs default to cleaned records where `state IN (OYO, OGUN, KWARA)`. All-state counts
remain available for reconciliation but are not dashboard defaults. Duplicate IDs remain counted
as source records and are separately reported as data-quality issues; they are never silently
dropped. Every API result includes `used`, `eligible`, and a coverage note.

## 1. Total DSS records

- **Purpose:** size of the register in the active filter scope.
- **Formula:** `COUNT(asset_dss rows)`.
- **Numerator/denominator:** all cleaned rows / all cleaned rows in scope.
- **Null handling:** no field-level exclusion.
- **Coverage:** 100%; labelled **DSS records** until duplicate-ID resolution is complete.
- **Filters:** state, region, business hub, feeder, status, condition, voltage and metering.
- **Owner:** IBEDC Technical Services/Data Management (confirmation pending).

## 2. Operating status distribution

- **Purpose:** active versus inactive DSS records.
- **Formula:** count by cleaned `status`; `INACTIVE` and `IN-ACTIVE` normalize to inactive.
- **Denominator:** all records in scope.
- **Null/invalid handling:** unknown/invalid status is a separate bucket and reduces classified
  coverage; never assume active.
- **Coverage:** classified records / all scoped records.

## 3. Equipment condition distribution

- **Purpose:** show known good/bad equipment and the material uncertainty.
- **Formula:** count by cleaned `condition`: good, bad, unknown.
- **Good:** source `GOOD`, `OK`, `OKAY`, or `GOD`.
- **Bad:** source `BAD` only.
- **Unknown:** missing, placeholder, or every other value.
- **Denominator:** all records in scope.
- **Coverage:** `(good + bad) / all scoped records`; the unknown bucket must always be displayed.
- **Guardrail:** a good/bad-only chart or percentage is prohibited.

## 4. Feeder-pillar metering distribution

- **Purpose:** whether the DSS feeder pillar has a recorded meter; this is not customer metering.
- **Formula:** count by `feeder_pillar_metering`: metered, unmetered, unknown.
- **Metered:** `METERED`; **unmetered:** `UNMETERED` or `NOT METERED`; **unknown:** `YES`,
  missing, placeholder, or unrecognized.
- **Denominator:** all records in scope.
- **Coverage:** `(metered + unmetered) / all scoped records`.
- **Guardrail:** meter-number presence never overrides classification; contradictions are DQ issues.
- **UI label:** **Feeder pillar metered**.

## 5. High-side voltage distribution

- **Purpose:** compare 11 kV and 33 kV DSS records.
- **Formula:** parse the leading 11 or 33 from `DSS_Voltage_Ratio`, including forms without `kV`.
- **Denominator:** all records in scope.
- **Null/invalid handling:** unrecognized values are unknown, not “other.” Low-side unit typos are
  ignored for classification. Asset Type is a consistency check only.
- **Coverage:** `(11 kV + 33 kV) / all scoped records`.

## 6. Recorded transformer rating total (provisional)

- **Purpose:** compare the recorded sum of transformer nameplate ratings.
- **Formula:** `SUM(rating_mva_unconfirmed)` over numeric, positive ratings.
- **Denominator:** all records in scope; `used` is records with a valid rating.
- **Unit:** source values are probably MVA because common values correspond to 500/300/200/100/
  50/25 kVA, but IBEDC confirmation is outstanding. UI/API must say **probable MVA—unit
  unconfirmed** and must not silently convert to kVA.
- **Coverage:** valid-rating records / all scoped records.
- **Filters:** state, region, business hub, feeder, status, condition, voltage and metering.

## Supporting dimensions, not KPIs

- Counts may be grouped by Region → Business Hub → Feeder → DSS.
- State is an independent geographic filter, not Region's parent.
- `DSS_Owner` is labelled **Owner/site label (as recorded)** and is not an ownership KPI.
- Feeder band is a grouping/filter dimension, not an outcome metric.

### Executive dashboard breakdowns

- State and Region comparisons group the filtered **DSS record count** by the recorded dimension
  and show active, inactive, and unknown-status components using the operating-status rules above.
  Metering comparisons use the same groups and separately show metered, unmetered, and unknown
  feeder-pillar classifications; unknown is never inferred as metered.
- Feeder analytics group by feeder ID, display a recorded name for context, and show total DSS
  records and the unmetered feeder-pillar subset. The ten largest groups by record count are shown;
  identifier/name conflicts remain Data Quality issues and are not silently merged away.
- Transformer rating distribution groups valid positive source ratings by their **exact recorded
  value**. It shows the ten most frequent values, without inferred bins or conversion. The label
  remains **probable MVA—unit unconfirmed**, and valid-rating coverage is always displayed.
- These breakdowns reuse the active KPI filters and denominators. They are supporting views of the
  six approved KPIs, not additional KPIs.

## Explicitly excluded

- Transformer loading: approximately 99% missing and explicitly excluded from analytics.
- Capture/sync freshness: source date components were lost.
- Queried/verified workflow completion: approximately 99.5%–99.8% missing.
- Loss, impedance, phase-reading, percent, or earth-resistance totals until units are confirmed.

## Independent verification

Before Phase 1 exit, total records, inactive count, condition distribution, metering distribution,
voltage distribution, and provisional rating total are recalculated directly from the workbook
with an independent read path. The reconciliation report records any difference rather than
changing formulas to force agreement.
