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
- Audit coverage for authentication, filters, tool calls, exports, and admin actions.
- Private short-lived export links and scheduled cleanup.
- Production secret storage, backup/restore guidance, dependency/container scanning, and log
  redaction review.

No authenticated ArcGIS credentials or live FeatureServer connection are part of V1.
