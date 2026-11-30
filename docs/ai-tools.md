# AI Data Copilot tools

Phase 4 foundation exposes `POST /api/v1/copilot/chat` as an opt-in development SSE endpoint.
Set `COPILOT_ENABLED=true`, `OPENAI_MODEL`, and `OPENAI_API_KEY` in the API process environment.
The timeout defaults to 30 seconds. Set `OPENAI_TEMPERATURE` only for models that support it.
Use synthetic prompts for development. The foundation has no access to the register.

The stream emits `ready` followed by `final` or `error`. The in-memory store uses an opaque
HTTP-only browser cookie and retains up to 100 sessions and 12 messages per session. Production
access requires authenticated identity and remains disabled. The tool list below is reserved
for later Phase 4 tasks.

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
