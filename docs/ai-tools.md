# AI Data Copilot tools

Phase 4 exposes `POST /api/v1/copilot/chat` as an opt-in development SSE endpoint.
Set `COPILOT_ENABLED=true`, `OPENAI_MODEL`, and `OPENAI_API_KEY` in the API process environment.
The timeout defaults to 30 seconds. Set `OPENAI_TEMPERATURE` only for models that support it.
Use synthetic prompts and a synthetic register for development verification.

The stream emits `ready` followed by `final` or `error`. The in-memory store uses an opaque
HTTP-only browser cookie and retains up to 100 sessions and 12 messages per session. Production
access requires authenticated identity and remains disabled.

The final SSE event uses `FinalMessage` with answer text, up to six tool envelopes, and suggested
follow-ups. Each envelope carries the tool outcome, bounded rows or aggregates, total matches,
a readable query specification, returned row count, coverage and optional record IDs. Optional
UI slots carry map, chart, table and export hints. Prompt V1 requires tool-backed numbers,
filters, coverage, explicit V1 state scope,
demo exclusion and clarification when a question is ambiguous.

`asset_query` is available to the development Copilot when a separate reader DSN is configured.
The model can propose one call per turn. The API validates its arguments, executes the scoped
query, and renders the answer directly from the result and evidence. Database rows and the
rendered answer are kept out of provider context. Unsupported calls, invalid arguments and
provider replies without a call yield the evidence-unavailable response in this slice.

`gis_map_filter` accepts the same canonical predicates and an optional highlight limit up to 50.
The envelope reports total matches, mappable matches and invalid-coordinate exclusions. Its
`highlight_dss` action includes capped register row IDs, filters and WGS84 bounds ordered west,
south, east, north. Bounds cover all mappable matches. If none are mappable, the response carries
coverage without a map action. Rerun the reader provisioning script to grant an existing role
access to validated geometry. The Copilot UI will consume the map action in a later task.

`spatial_proximity` accepts a WGS84 point or an exact, unique V1 DSS asset ID with valid
coordinates. It returns up to 50 nearest rows, ordered by geodesic distance in metres. An
optional radius can be up to 100,000 metres. Asset-origin searches exclude the origin row.
Coverage counts all filtered targets before the distance cutoff. Hub origins require an
authoritative hub location source, which is unavailable. Rerun reader provisioning to grant
the normalized asset ID used for origin lookup.

`data_quality_inspector` reads stored flags for missing fields, duplicate IDs, invalid
coordinates, inconsistent classifications and incomplete surveys. It reports issue counts
by rule, the distinct affected DSS count, and up to 50 supporting register IDs. Coverage is
the filtered population checked against the stored flags. It does not imply that a fresh
survey or revalidation occurred. Rerun reader provisioning to grant the join and rule columns.

`chart_generator` requests a grouped `asset_query` in the same turn and derives its points
from that envelope. It supports bar charts and complete count donuts. Bar charts disclose
truncated groups and preserve missing rating sums as null. A turn returns both the source and
chart envelope. Labels and values come from the query, and recorded rating units stay unconfirmed.

`report_builder` prepares an Excel or PDF report definition from a governed count or recorded
rating sum. The response includes the source query envelope, filters, snapshot date, sections
and coverage. Excel report generation is enabled in development when
`COPILOT_EXPORT_SIGNING_KEY` is set to a private value of at least 32 bytes. Workbooks include
summary, optional grouped breakdown and Notes & coverage sheets. Downloads expire after five
minutes and require the issuing browser session. Generation and authorized downloads emit
structured events with the export ID. Keep `COPILOT_EXPORT_DIR` private and arrange retention
cleanup for files on disk. PDF exports use the same settings and private download flow and
include an executive summary, optional count chart and group table, and filters and coverage.
See ADR 003 for the renderer choice and font limitations.

The standalone Reports workspace sends its shared filters and selected report options to
`POST /api/v1/copilot/reports`. It reuses the same reader, renderer, audit events and private
download flow. Development reports can run with `COPILOT_ENABLED`, the reader DSN and the
export signing key configured, without an OpenAI model or credential. Production access
remains disabled pending role enforcement.

Choose the condition and feeder-pillar metering PDF template for a combined executive
report. Both sections share the same register filters and each reports its own classified
and eligible counts alongside Unknown. Copilot selects this template with
`template: "condition_metering"` and `format: "pdf"`.

From the map, **Use map snapshot in a report** stages the current PNG in tab memory and opens
Reports with the active filters. The image is submitted only when generating a PDF. The API
accepts a single PNG up to 4 MiB and 8 million pixels, re-encodes it without source metadata,
and labels it as a browser-captured reference view. Demo imagery retains a visible warning.
The reporting request sends the image only to the local API.

The web workspace shares one Copilot conversation across route navigation. Use the floating
Copilot button or the dedicated Copilot page. The evidence drawer shows the filters, coverage,
warnings and links to supporting register rows returned in the final SSE event. Stop cancels
the browser request. The panel renders governed bar and donut charts with coverage notes and
accessible values. **Show on map** opens the returned bounds and highlights matching IDs already
loaded by the scoped map. It reports the loaded count separately from requested IDs. It leaves
the rest of the map as geographic context.

The floating panel has compact and expanded sizes. Reset clears the browser's server-side
conversation. Regenerate replaces the last matching turn and preserves it if retry fails.
Suggested prompts populate the composer. Users can copy an answer or download the bounded
rows and aggregates already returned to the browser as CSV. The CSV includes the query and
coverage note, and formula-like text is escaped.

The query builder accepts canonical filters, equality or membership, count and provisional
recorded-rating sum. Group and row output is capped at 50. Rating sums retain used and eligible
counts. The recorded unit is still unconfirmed. V1 state scope applies to every statement.

After migrations, a DBA can run `scripts/provision_copilot_reader.sql` against the intended
database and grant the resulting group role to a dedicated, non-privileged login. Store the
login DSN in `COPILOT_DATABASE_URL`. The runner never falls back to the main database login.
It checks effective privileges and starts a read-only transaction with a statement timeout
from `COPILOT_QUERY_TIMEOUT_MS`, which defaults to 3,000 ms.

V1 exposes exactly these six governed tools:

1. `asset_query`
2. `gis_map_filter`
3. `spatial_proximity`
4. `data_quality_inspector`
5. `chart_generator`
6. `report_builder`

Tool dispatch validates Pydantic inputs and applies scope and result limits. Database access uses
allowlisted parameterized queries and a read-only role. Responses carry filters, evidence and
coverage. Chat, report generation and conversation reset share a per-peer request limit of 20
requests per minute by default (`COPILOT_REQUESTS_PER_MINUTE`). The development limit is local
to each API process. Excess requests receive HTTP 429 with `Retry-After`.

## Golden prompts

The offline fixture suite scripts the provider calls and verifies the resulting evidence.

| Prompt | Expected sequence | Independent check |
| --- | --- | --- |
| Show all inactive distribution substations in Ogun State. | `asset_query` | Scoped inactive count and first 50 register IDs. |
| Which feeders in Kwara have the highest number of unmetered DSS? | `asset_query` | Grouped unmetered feeder-pillar counts from the register. |
| Map all 11 kV distribution substations in Oyo with bad equipment conditions. | `gis_map_filter` | Mappable count and IDs from the spatial service. |
| Compare installed transformer capacity across Oyo, Ogun and Kwara. | `asset_query` → `chart_generator` | Per-state recorded ratings from the KPI service, with unconfirmed units. |
| Identify DSS records with invalid coordinates, duplicate IDs or missing technical information. | `data_quality_inspector` with `register_integrity` | Direct issue join and distinct affected rows. |
| Generate an executive PDF report on transformer conditions and metering coverage across the three states. | `asset_query` → `report_builder` | KPI coverage for both measures and a session-bound PDF download. |

Negative cases cover an out-of-scope state, loading analysis with insufficient coverage,
write intent, demo routes, and instruction-like record text. These tests verify server dispatch
and evidence with a scripted provider. Live model routing remains outside this suite.

## Optional live smoke test

Use a local development API with only synthetic fixtures and a dedicated read-only Copilot
database login. Enable Copilot, set the configured model and API key in the process environment,
and ask the Ogun inactive-assets golden prompt. Compare the displayed counts, filters and record
IDs with the synthetic database. Keep the key in the local environment and omit live calls from
CI. See the [Phase 4 validation record](phase-4-validation.md) for the offline checks.
