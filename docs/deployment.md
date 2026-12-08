# Private deployment and recovery

The production Compose file runs PostgreSQL on an internal network. The API and web expose
loopback ports for an existing private TLS reverse proxy. Production liveness and database
readiness are available, and register access is closed until an organisational identity
provider is integrated. The ArcGIS Enterprise gateway is an external link.

## Build and configure

Build both targets from a reviewed commit. Store image digests and the migration revision in
the release record. The web build embeds browser configuration. The default API base is
`/api/v1`. Provide the approved Enterprise gateway URL and any browser-restricted basemap
key as build arguments when needed. The web image includes the Next.js standalone output and
static assets. [Next.js standalone output](https://nextjs.org/docs/app/api-reference/config/next-config-js/output)

The web Docker build defaults to two Turbopack tasks to reduce peak memory on smaller
builders. `TURBO_TASKS_AVAILABLE_PARALLELISM` can be supplied as a build argument for a
builder with a different CPU and memory budget.

```powershell
docker build --target production -t ibedc-api:<release> apps/api
docker build --target production -t ibedc-web:<release> --build-arg ARCGIS_ENTERPRISE_URL=https://gis.ibedc.com/arcgis apps/web
```

Set the image references and runtime settings from [the deployment template](../deploy/.env.example).
Store the actual file and mounted PostgreSQL password outside the checkout with operator-only
permissions. Use an encrypted volume or encrypted managed storage for PostGIS and backups.
Provision distinct credentials for schema changes, API reads and audit storage. The browser
receives only public build variables. See [security configuration](security.md).

Configure the private HTTPS proxy to forward `/api/v1/*`, `/health` and `/ready` to the
loopback API port and other requests to the loopback web port. Preserve the original request
scheme for cookies. Set `FORWARDED_ALLOW_IPS` to the addresses from which the container
actually receives trusted proxy connections. Disable SSE response
buffering, and apply the configured request limits. With a shared origin, leave the CORS
allowlist empty. For a separate approved web origin, supply an explicit CORS list and build
with the correct `NEXT_PUBLIC_API_BASE_URL`.

## Start a fresh stack

```powershell
$stack = @('--env-file', '<secured-runtime-env>', '-f', 'docker-compose.production.yml')
docker compose @stack up -d --wait db
docker compose @stack run --rm --no-deps migrate
```

Provision the API login before starting the API. Grant it USAGE on the schema and SELECT on
`alembic_version`, `asset_dss`, `data_quality_issue` and `ingest_batch`. Keep staging and
write privileges with the ingest or migration login. Provision audit or Copilot roles
separately when needed. Use `psql` password prompts or the deployment secret store and keep
credentials out of shell history.

```powershell
docker compose @stack up -d --wait
docker compose @stack ps -a
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/ready
```

Use the configured API port if it differs. Expect the migration job to exit successfully,
then the API and web to become healthy. `/health` checks the process. `/ready` verifies
connectivity, PostGIS and the packaged Alembic revision. A migration failure blocks dependent
services. Register endpoints remain closed until production identity is available. [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/)

## Refresh the snapshot

Run the repository ingest command from a secured operator environment with the ingest
credential injected as `DATABASE_URL`. Keep the approved workbook in the ignored
`data/private/` directory. Use the approved column map and reviewed application revision.

```powershell
uv run --locked --project apps/api python -m scripts.ingest --file '<approved-workbook-path>'
```

Review staged, cleaned and invalid counts and rerun the identical file to confirm the
existing batch is returned. During refresh, record the previous batch and take a verifiable
backup. Review V1 counts and approval before reopening access. This CLI runs separately from
the API and can use a restricted network connection or a temporary operator container on the
storage network.

## Backup, restore and rollback

Use PostgreSQL 18 client tools on the private network. Inject credentials through the
operator secret store or a protected password file. Write archives directly to encrypted
storage. Preserve role and PostGIS provisioning alongside the backup plan. [PostgreSQL backup documentation](https://www.postgresql.org/docs/18/backup-dump.html)

```text
pg_dump --format=custom --file=<encrypted-path>/<snapshot>.dump --dbname=<source>
pg_restore --list <encrypted-path>/<snapshot>.dump
pg_restore --exit-on-error --dbname=<fresh-isolated-target> <encrypted-path>/<snapshot>.dump
```

Confirm the restore target is isolated and empty before restoring. Verify PostGIS, the
expected migration head, record and batch counts, grants and audit access. Record the
restore duration and reconciliation totals. Keep export files out of the backup.

For an application rollback on a compatible schema, set both image references to the
previous reviewed digests, recreate the services, and repeat readiness and browser probes.
If the earlier release expects another schema head, keep the current database available,
restore the pre-change backup into a fresh isolated database, verify it and switch the API
and migration connections to the restored database. Keep ingress closed through the
cutover and resume access after reconciliation. A down migration can discard data and
requires a separately reviewed recovery decision.

## Synthetic deployment drill

The isolated local PostGIS stack started with a fresh volume and no database port published.
The production API image rejected the previous migration revision, then returned successful
liveness and readiness after the migration job reached `20261201_0002`. The read-only API
login could select assets and lacked insert privileges. Anonymous register access returned
HTTP 503 while production identity was disabled.

The fixture workbook produced 300 staged records, 300 cleaned records and 25 rows flagged
invalid. The second run reused the completed batch. A custom-format archive restored into a
fresh database with identical staging, cleaned and batch counts, matching migration revision,
PostGIS and the read-only grants. The API became ready after its connection switched to the
restored database.

The Docker builder had about 8 GiB of memory. The first web build was killed by the
kernel during Turbopack compilation. The two-task retry exhausted swap before producing
an image and was stopped. The web image build and full-stack smoke checks still need a
Linux builder with additional memory. Rollback to an earlier image pair remains
unverified. The database restore and connection cutover were verified independently.

On 2 December 2026, the Tailwind loader was narrowed to the `globals.css` filename.
Chromium verified both the Tailwind spacing token and the ArcGIS dark-theme outline
style on the keyless map. A clean production build with the verified rule still
reached about 6.6 GiB of compiler resident memory and was stopped at 210 MiB of
remaining Docker swap after approximately 19 minutes. Docker stayed responsive.
GitHub Actions subsequently built both patched production images and passed both
vulnerability scans. [Production image scan run](https://github.com/oluwap3lumi/ibedc-geointelligence-ai/actions/runs/46849789451)

The CI deployment smoke check starts both production images with an empty, isolated PostGIS
database and a synthetic read-only API login. It verifies migration ordering, readiness,
the anonymous register access gate, and delivery of CSS and JavaScript from the web image.
It uses the same images as the container scan.

For the synthetic rollback rehearsal, run the CI workflow manually with
`rehearse_rollback=true`. It builds the candidate images and the pinned earlier pair
from commit `be22797`, checks that the migration files match, and swaps both application
containers on the original PostGIS container. It verifies the image IDs, migration
revision, readiness, anonymous access denial, and static assets after the swap.

On 8 December 2026, candidate `abb1879` rolled back to `be22797` in Linux CI.
Both production deployments passed the checks against the original synthetic database
at migration `20261201_0002`. This rehearsal covers an application rollback on a
compatible schema. The selected hosting environment still needs its own rehearsal.
[Rollback rehearsal run](https://github.com/oluwap3lumi/ibedc-geointelligence-ai/actions/runs/47982244287)
