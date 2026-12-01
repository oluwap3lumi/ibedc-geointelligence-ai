# Security baseline

Status: Development access control is implemented. Production identity configuration is pending.

## Implemented controls

- Private workbooks, `data/private/`, dotenv secrets, and exports are ignored by Git.
- A tracked pre-commit hook and CI scanner reject forbidden paths without reading file contents.
- CI uses synthetic/configuration inputs only and has read-only repository permissions.
- Secrets are configuration values; `.env.example` contains placeholders only.
- API settings are validated and database URLs are represented as secrets.
- Request logs use route templates and server-generated references. They exclude bodies,
  raw path values, query values and client-provided request IDs.
- Local service ports bind to loopback interfaces.
- Dependency versions and CI actions are pinned; dependency audit is part of CI.
- Next.js telemetry is disabled in development containers and CI.
- Development sign-in uses configured local credentials and a short-lived, HTTP-only signed
  cookie. The default expiry is 15 minutes. HTTPS sets the Secure attribute. Login accepts
  browser requests from configured origins.
- The API requires a verified session for V1 data reads. Analysts and admins can export,
  request reports, and inspect per-record quality details. Copilot applies those checks during
  dispatch and binds downloads to the signed-in session and the conversation.
- V1 API responses default to private, non-cacheable responses.
- Web headers restrict framing, object content, base URLs and form destinations and disable
  camera, microphone and geolocation access. API responses apply framing and content-type
  protections. Signed downloads retain their no-referrer policy.
- CI runs `uv audit --locked`, `npm audit`, and a digest-pinned Trivy scan of development
  images. The image scan fails on fixable high and critical findings. Scan production images
  as part of the release workflow once those image targets exist.

## Required later-phase controls

- Configure an organizational identity provider and enable production access through the
  identity adapter. Production currently denies V1 data access and development sign-in.
- Apply admin authorization to ingest and user management when those interfaces are available.
- At the production edge, configure HTTPS and HSTS, trusted proxy addresses, read timeouts,
  concurrency limits and distributed rate limits. Restrict CORS to the deployed web origins.
- Approve the audit retention period and schedule controlled cleanup. Ingest and user
  administration events depend on those interfaces.
- Provision production secrets and verify a restore on isolated secured infrastructure.

No authenticated ArcGIS credentials or live FeatureServer connection are part of V1.

## Audit log

Apply the audit migration, then set `AUDIT_DATABASE_URL` to the service login for the audit
database. Grant that login schema usage, INSERT and SELECT on `public.audit_event`, and
USAGE on `public.audit_event_id_seq`. Keep migration and retention privileges separate.
The Copilot reader receives no audit table privileges. Administrators can open the audit log
from the Session page and filter by role or action.

Events retain a server-generated request reference, a hash-derived session reference, the role,
a route template, status and available returned-row counts. Query filters retain allowlisted
field names and V1 state codes. Copilot dispatch records the allowlisted tool name and outcome.
Completed calls retain the evidence row count. Prompt text, tool arguments, credentials, record
values and signed URLs are excluded.
Download events record the response status when issued. Interrupted transfers can still have
a successful response status. Local identities represent configured role accounts.

Audit storage uses a separate database connection. When storage fails, the application
operation continues and emits a sanitized persistence error. Monitor these errors for audit
gaps. The admin view returns a service-unavailable response when storage is disabled or unreadable.
Retention is pending approval. A proposed starting period is 90 days, with deletion restricted
to a designated operator and no scheduled deletion until the period is approved.

## Request limits and export retention

Development defaults allow 10 sign-ins, 20 combined Copilot chat, reset and report requests,
and 60 signed export downloads per peer per minute, with separate budgets for each group.
These limits are local to an API worker. Configure the reverse proxy to supply a trusted peer
address. Request bodies are capped before JSON parsing at 8 KiB for sign-in, 32 KiB for chat,
1 KiB for reset and 6 MiB for reports. The report cap accommodates the existing 4 MiB PNG
limit after base64 encoding. Match this limit at the proxy and apply a request read timeout.

Signed export links expire after five minutes. An API worker with exports configured sweeps
at startup and every five minutes by default. It removes only generated PDF, XLSX and
orphaned temporary files older than one hour. Retention and sweep frequency are configurable.
Keep the export directory private, outside static hosting and separate from backups.

Copilot tool inputs remain allowlisted and bounded. Tool results supply evidence, and model
history excludes records and report links. Report links combine a short token expiry, the
authenticated session and conversation ownership. Rate limits and cleanup bound repeated
generation and disk retention.

## Secrets and database recovery

Keep API keys, database credentials and signing keys in the deployment secret store. Inject
them into the API process at runtime. Keep separate credentials for migrations and ingest,
API reads, Copilot reads and audit storage. Use an independent key for each signing purpose.
Rotating a signing key invalidates the sessions or links issued under that key. Keep dotenv
files local and excluded from build contexts, and use encrypted database volumes and backups.

Use PostgreSQL backups appropriate to the recovery objectives, with encrypted off-host
storage and operator-only access. A custom-format `pg_dump` can support an isolated logical
restore drill with `pg_restore`. Keep database roles and PostGIS provisioning in the recovery
plan. Restore into a fresh encrypted target, then verify PostGIS, the migration head, scoped
record counts, role grants and audit access. Capture the duration and aggregate checks without
copying database contents into logs. The database owner must establish the backup schedule,
retention, recovery objectives and restore sign-off. [PostgreSQL backup documentation](https://www.postgresql.org/docs/18/backup-dump.html)
