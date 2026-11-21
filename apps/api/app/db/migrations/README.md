# Database migrations

Run from `apps/api` with a configured `DATABASE_URL`:

```text
uv run alembic upgrade head
```

Migrations use the privileged ingest/migration role. The later API and copilot read paths use a
separate read-only role.
