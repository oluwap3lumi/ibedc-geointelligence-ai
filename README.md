# IBEDC GeoIntelligence AI

The map's **DEMO DATA** toggle loads fictional feeder routes and connectivity from a separate
GeoJSON endpoint. Regenerate the checked-in overlay with `python scripts/make_demo_network.py`.
The generator uses a fixed seed and reads no workbook or database. DSS analytics, proximity
queries and register exports use the asset tables exclusively.

Enterprise geospatial intelligence for IBEDC's governed technical asset register. V1 will provide
an executive command centre, read-only asset APIs, geographic intelligence for Oyo, Ogun, and
Kwara, and an evidence-backed AI Data Copilot.

## Current status

Phase 4 is tagged `v0.4.0`. The executive dashboard, GIS workspace, Copilot and reports are
available locally. Phase 5 production readiness is in progress. CI validates migrations, ingest
and application flows using synthetic data.

## Prerequisites

- Docker Desktop with Compose
- Python 3.12 and uv 0.13.8 for host-side backend development
- Node.js 24.20.0 and npm for host-side frontend development
- GNU Make for the convenience commands

## Local development

Copy `.env.example` to `.env` and replace the local-only database password. Never place the real
workbook anywhere except `data/private/`.

Set `AUTH_MODE=dev`, generate an independent random `AUTH_SIGNING_KEY` of at least 32 bytes,
and set a distinct random password of at least 16 bytes for each local role you need. Leave
unused roles blank. For host-side API runs, supply the same settings to the API process.
Use the **Session** link in the web app to sign in. Use the same hostname for the web and
API origins, such as `localhost` on both ports, so the browser sends the session cookie.

```text
make dev
```

The default endpoints are:

- Web: `http://localhost:3000`
- API health: `http://localhost:8000/health`
- PostgreSQL/PostGIS: `localhost:5432`

Apply migrations and ingest the private workbook from the repository root:

```text
cd apps/api
uv run alembic upgrade head
cd ../..
uv run --project apps/api python -m scripts.ingest --file "data/private/TECHNICAL DATA AS AT 30-10-2026.xlsx"
```

The ingest command logs aggregate reconciliation only. Re-running the identical file hash returns
the existing batch without inserting rows.

If port 3000 is occupied, set `WEB_PORT` in the ignored `.env` file.

## Private deployment

For private hosting, see the [deployment and recovery runbook](docs/deployment.md).
For release verification and open production checks, see the [Phase 5 release report](docs/phase-5-release-report.md).

The GitHub Pages workflow publishes a static interface preview without a data backend.
It builds the web app with `NEXT_PUBLIC_PAGES_PREVIEW=1` and uploads only the static export.

## Quality commands

```text
make lint
make typecheck
make test
```

Backend commands run from `apps/api` with uv. Frontend commands run from `apps/web` with npm. The
tracked pre-commit hook rejects Excel workbooks, `data/private/**`, dotenv secrets, and generated
exports. Configure a fresh clone with:

```text
git config core.hooksPath .githooks
```

## Data privacy

The source workbook is private, ignored by Git, and must never be copied into documentation,
fixtures, logs, prompts, or commits. Tests and CI use synthetic fixtures only. See `AGENTS.md` for
the complete non-negotiable rules and `BUILD_PLAN.md` for phased delivery.
