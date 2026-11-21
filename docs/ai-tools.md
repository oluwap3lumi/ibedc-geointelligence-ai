# AI Data Copilot tools

Status: Contracts reserved for Phase 4; no copilot or tool implementation exists in Phase 0.

V1 will expose exactly these six governed tools:

1. `asset_query`
2. `gis_map_filter`
3. `spatial_proximity`
4. `data_quality_inspector`
5. `chart_generator`
6. `report_builder`

All tools will use validated Pydantic inputs, allowlisted parameterized queries, read-only database
access, capped results, coverage metadata, evidence, and auditable filters. The model will never
receive raw SQL or database write capability. Detailed schemas, negative cases, and golden prompt
sequences will be documented during Phase 4 after the approved data layer exists.
