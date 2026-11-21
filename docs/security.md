# Security baseline

Status: Phase 0 controls implemented; detailed threat model expands through Phase 5.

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

## Required later-phase controls

- API-enforced RBAC for viewer, analyst, and admin roles.
- Separate privileged migration/ingest and read-only copilot database roles.
- Rate limits, timeouts, cancellation, CORS allowlists, and security headers.
- Prompt-injection defenses, minimal model data exposure, and capped tool results.
- Audit coverage for authentication, filters, tool calls, exports, and admin actions.
- Private short-lived export links and scheduled cleanup.
- Production secret storage, backup/restore guidance, dependency/container scanning, and log
  redaction review.

No authenticated ArcGIS credentials or live FeatureServer connection are part of V1.
