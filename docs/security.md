# Security baseline

Status: Development access control is implemented. Production identity configuration is pending.

## Implemented controls

- Private workbooks, `data/private/`, dotenv secrets, and exports are ignored by Git.
- A tracked pre-commit hook and CI scanner reject forbidden paths without reading file contents.
- CI uses synthetic/configuration inputs only and has read-only repository permissions.
- Secrets are configuration values; `.env.example` contains placeholders only.
- API settings are validated and database URLs are represented as secrets.
- Request logs exclude bodies and query values and use structured request IDs.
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

## Required later-phase controls

- Configure an organizational identity provider and enable production access through the
  identity adapter. Production currently denies V1 data access and development sign-in.
- Apply admin authorization to ingest, audit and user-management interfaces when available.
- Separate privileged migration/ingest and read-only copilot database roles.
- Rate limits, timeouts, cancellation, CORS allowlists, and security headers.
- Prompt-injection defenses, minimal model data exposure, and capped tool results.
- Approve the audit retention period and schedule controlled cleanup. Ingest and user
  administration events depend on those interfaces.
- Private short-lived export links and scheduled cleanup.
- Production secret storage, backup/restore guidance, dependency/container scanning, and log
  redaction review.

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
