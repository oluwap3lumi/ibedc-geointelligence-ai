# ADR 001: V1 stack and monorepo baseline

- Status: Accepted
- Date: 2026-11-17
- Decision owners: IBEDC GeoIntelligence AI project leadership

## Context

V1 needs one governed delivery unit for a typed web application, a read-only analytical API,
PostGIS-backed spatial queries, repeatable private-workbook ingestion, and an evidence-backed AI
copilot. The source register is private and tests must never depend on it.

## Decision

Use the stack mandated in `AGENTS.md`:

- Next.js App Router, React, strict TypeScript, Tailwind CSS, and shadcn/ui for the web application.
- FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, and psycopg 3 on Python 3.12 for the API.
- PostgreSQL with PostGIS for relational and spatial storage.
- Polars and GeoPandas for data processing.
- ArcGIS Maps SDK for JavaScript behind a `MapDataSource` abstraction in Phase 3.
- OpenAI Responses API behind an `LLMClient` abstraction with exactly six governed tools in
  Phase 4.
- Docker Compose for local development and separate `apps/api` and `apps/web` packages in one
  repository.

Phase 0 baselines are pinned through lockfiles and container digests. Current direct application
baselines include Python 3.12.15, FastAPI 0.163.1, Next.js 16.4.6, React 19.3.1, Tailwind CSS
4.3.5, PostgreSQL 18, and PostGIS 3.7.

## Consequences

- The API and web application can evolve independently while sharing one CI and privacy boundary.
- Third-party API details must be verified against official documentation or installed package
  types at the phase where they are used.
- The real workbook remains outside version control; CI operates only on synthetic fixtures.
- Copilot database access will use a separate read-only role and validated allowlisted queries.
- ArcGIS authentication, verified network topology, editing, outage history, and other post-V1
  capabilities are not scaffolded.

## Alternatives not selected

- A single full-stack JavaScript service was rejected because the mandated ingestion and spatial
  analytics stack is Python-based.
- A live ArcGIS FeatureServer integration was deferred because V1 requires only a configurable
  external gateway and an adapter boundary.
- Direct model-generated SQL was rejected because all AI data access must be governed,
  parameterized, allowlisted, capped, and auditable.
