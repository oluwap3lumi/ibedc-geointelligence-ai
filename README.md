# IBEDC GeoIntelligence AI

The map's **DEMO DATA** toggle loads fictional feeder routes and connectivity from a separate
GeoJSON endpoint. Regenerate the checked-in overlay with `python scripts/make_demo_network.py`.
The generator uses a fixed seed and reads no workbook or database. DSS analytics, proximity
queries and register exports use the asset tables exclusively.

Enterprise geospatial intelligence for IBEDC's governed technical asset register. V1 will provide
an executive command centre, read-only asset APIs, geographic intelligence for Oyo, Ogun, and
Kwara, and an evidence-backed AI Data Copilot.

## Current status

Phase 1 is complete: the private workbook can be profiled and idempotently ingested into a
traceable PostGIS schema, documented KPIs are exposed through read-only `/api/v1` endpoints, and
CI validates migrations and ingest using only the 300-row synthetic fixture. Phase 2 has not
started.

## Prerequisites

- Docker Desktop with Compose
- Python 3.12 and uv 0.13.8 for host-side backend development
- Node.js 24.20.0 and npm for host-side frontend development
- GNU Make for the convenience commands

## Local development

Copy `.env.example` to `.env` and replace the local-only database password. Never place the real
workbook anywhere except `data/private/`.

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
