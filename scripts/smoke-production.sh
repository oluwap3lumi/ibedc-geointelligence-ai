#!/usr/bin/env bash
set -euo pipefail

# Run from the repository root with the two production images already built.
secret_dir=$(mktemp -d)
project="ibedc-smoke-${GITHUB_RUN_ID:-$$}-${GITHUB_RUN_ATTEMPT:-1}"
export IBEDC_API_IMAGE=${IBEDC_API_IMAGE:-ibedc-api:ci}
export IBEDC_WEB_IMAGE=${IBEDC_WEB_IMAGE:-ibedc-web:ci}
export POSTGRES_DB=ibedc_smoke POSTGRES_USER=ibedc_smoke_owner
export POSTGRES_PASSWORD_FILE="$secret_dir/postgres-password"
export MIGRATION_DATABASE_URL=postgresql+psycopg://ibedc_smoke_owner:synthetic-owner-only@db/ibedc_smoke
export API_DATABASE_URL=postgresql+psycopg://ibedc_smoke_reader:synthetic-reader-only@db/ibedc_smoke
export PRIVATE_API_PORT=18684 PRIVATE_WEB_PORT=18685
export AUDIT_DATABASE_URL= CORS_ORIGINS='[]' FORWARDED_ALLOW_IPS=127.0.0.1
compose=(docker compose -p "$project" -f docker-compose.production.yml)
printf '%s\n' synthetic-owner-only > "$POSTGRES_PASSWORD_FILE"

cleanup() {
    local status=$?
    if (( status != 0 )); then
        "${compose[@]}" ps -a || true
        "${compose[@]}" logs --tail=40 || true
    fi
    "${compose[@]}" down --timeout 15 || true
    rm -f -- "$POSTGRES_PASSWORD_FILE"
    rmdir -- "$secret_dir"
}
trap cleanup EXIT

"${compose[@]}" up -d --wait --wait-timeout 120 db
"${compose[@]}" run --rm --no-deps migrate
"${compose[@]}" exec -T db psql -Xq -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" <<'SQL'
CREATE ROLE ibedc_smoke_reader LOGIN PASSWORD 'synthetic-reader-only';
GRANT USAGE ON SCHEMA public TO ibedc_smoke_reader;
GRANT SELECT ON alembic_version, asset_dss, data_quality_issue, ingest_batch TO ibedc_smoke_reader;
SQL
"${compose[@]}" up -d --wait --wait-timeout 180

verify_deployment() {
    python3 - <<'PY'
import json
import os
import re
from urllib.error import HTTPError
from urllib.request import urlopen

api = f"http://127.0.0.1:{os.environ['PRIVATE_API_PORT']}"
web = f"http://127.0.0.1:{os.environ['PRIVATE_WEB_PORT']}"

with urlopen(api + "/health", timeout=10) as response:
    assert json.load(response)["environment"] == "production"
with urlopen(api + "/ready", timeout=10) as response:
    assert json.load(response) == {"ready": True}
try:
    with urlopen(api + "/api/v1/assets", timeout=10):
        raise AssertionError("Anonymous register request was allowed")
except HTTPError as error:
    assert error.code == 503, error.code
    assert json.load(error)["detail"] == "Authentication is unavailable"

with urlopen(web + "/", timeout=10) as response:
    assert response.headers["X-Frame-Options"] == "DENY"
    html = response.read().decode()
assert "IBEDC" in html
for suffix in ("css", "js"):
    asset = re.search(rf'["\'](/_next/static/[^"\']+\.{suffix})["\']', html)
    assert asset, f"No {suffix} asset referenced by the web image"
    with urlopen(web + asset[1], timeout=10) as response:
        assert response.read(1), f"Empty {suffix} asset"
print("Production migrations, readiness, access gate, and web assets passed")
PY
}

verify_deployment

if [[ -n ${IBEDC_ROLLBACK_API_IMAGE:-} || -n ${IBEDC_ROLLBACK_WEB_IMAGE:-} ]]; then
    : "${IBEDC_ROLLBACK_API_IMAGE:?Set both rollback image references}"
    : "${IBEDC_ROLLBACK_WEB_IMAGE:?Set both rollback image references}"
    db_container=$("${compose[@]}" ps -q db)
    migration_revision=$("${compose[@]}" exec -T db psql -XAt -v ON_ERROR_STOP=1 \
        -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c 'SELECT version_num FROM alembic_version')

    export IBEDC_API_IMAGE="$IBEDC_ROLLBACK_API_IMAGE"
    export IBEDC_WEB_IMAGE="$IBEDC_ROLLBACK_WEB_IMAGE"
    "${compose[@]}" up -d --no-deps --force-recreate --wait --wait-timeout 180 api web

    [[ -n "$db_container" && "$db_container" == "$("${compose[@]}" ps -q db)" ]]
    [[ -n "$migration_revision" && "$migration_revision" == "$("${compose[@]}" exec -T db \
        psql -XAt -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
        -c 'SELECT version_num FROM alembic_version')" ]]
    for service in api web; do
        image_var="IBEDC_${service^^}_IMAGE"
        container=$("${compose[@]}" ps -q "$service")
        [[ "$(docker inspect --format '{{.Image}}' "$container")" == \
            "$(docker image inspect --format '{{.Id}}' "${!image_var}")" ]]
    done
    verify_deployment
    printf 'Rollback passed with the original PostGIS container at migration %s\n' "$migration_revision"
fi
