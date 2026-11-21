# Data-quality rules

Status: Baseline policy recorded; field bindings pending Phase 1 approval.

## Confirmed missing-value policy

Treat empty strings, whitespace, `N/A`, `NA`, `-`, `--`, and textual `null` as missing. Additional
sentinel values, including impossible zero values, require field-specific review before use.

## Planned Phase 1 checks

- non-numeric, swapped, `(0,0)`, and out-of-Nigeria coordinates,
- declared-state boundary mismatches when authoritative boundaries are available,
- duplicate asset identifiers without silent removal or merging,
- missing approved mandatory fields,
- inconsistent approved classifications,
- incomplete field-survey records.

Invalid coordinates remain in the register, are excluded from geometry and maps, and are reported
as data-quality issues. Rule identifiers, severity, record references, and exact field bindings
will be added after the column map is approved.
