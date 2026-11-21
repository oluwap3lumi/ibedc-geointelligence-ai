# IBEDC GeoIntelligence AI

Enterprise geospatial intelligence for IBEDC's governed technical asset register. V1 will provide
an executive command centre, read-only asset APIs, geographic intelligence for Oyo, Ogun, and
Kwara, and an evidence-backed AI Data Copilot.

## Current status

Phase 0 establishes the repository, local PostGIS stack, typed FastAPI health service, Next.js
placeholder, privacy controls, tests, and CI. Data profiling and all business definitions begin in
Phase 1 and require explicit review before schema or KPI implementation.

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
