"""Idempotent Polars-to-PostGIS workbook ingest pipeline."""

from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any, Final
from uuid import UUID, uuid4

import polars as pl
import yaml
from sqlalchemy import Engine, insert, select
from sqlalchemy.orm import Session

from app.db.models import AssetDss, DataQualityIssue, IngestBatch, StagingDssRaw
from app.ingest.normalizer import Issue, NormalizedAsset, normalize_record

BATCH_SIZE: Final = 1_000


@dataclass(frozen=True)
class IngestResult:
    """Aggregate ingest reconciliation safe for logs and CLI output."""

    batch_id: UUID
    reused: bool
    staged_count: int
    cleaned_count: int
    invalid_count: int
    issue_count: int
    v1_scope_count: int
    valid_geometry_count: int


@dataclass(frozen=True)
class PreparedRow:
    """One source row prepared for staging, cleaning, and issue loading."""

    source_row: int
    raw_record: dict[str, Any]
    asset: NormalizedAsset
    issues: tuple[Issue, ...]


def sha256_file(path: Path) -> str:
    """Hash the source workbook for idempotency."""

    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _column_headers(column_map_path: Path) -> tuple[str, ...]:
    payload = yaml.safe_load(column_map_path.read_text(encoding="utf-8"))
    sheets = payload.get("sheets", [])
    if len(sheets) != 1:
        raise ValueError("Phase 1 expects exactly one mapped worksheet")
    return tuple(column["raw_header"] for column in sheets[0]["columns"])


def read_workbook(source_path: Path, column_map_path: Path) -> pl.DataFrame:
    """Read the approved worksheet through Polars/FastExcel and select mapped headers."""

    headers = _column_headers(column_map_path)
    frame = pl.read_excel(
        source_path,
        sheet_name="TECHNICAL DATA",
        engine="calamine",
        infer_schema_length=None,
    )
    missing = sorted(set(headers) - set(frame.columns))
    if missing:
        raise ValueError(f"Workbook is missing {len(missing)} approved headers")
    return frame.select(headers)


def _json_value(value: object) -> Any:
    if value is None or isinstance(value, str | int | float | bool):
        return value
    if isinstance(value, Decimal | date | datetime | time):
        return value.isoformat() if hasattr(value, "isoformat") else str(value)
    return str(value)


def _safe_raw_record(row: dict[str, Any]) -> dict[str, Any]:
    return {header: _json_value(value) for header, value in row.items()}


def _relationship_issues(rows: list[PreparedRow]) -> dict[int, list[Issue]]:
    """Return dataset-level duplicate and mapping issues by source row."""

    findings: dict[int, list[Issue]] = defaultdict(list)
    asset_counts = Counter(row.asset.asset_id for row in rows if row.asset.asset_id is not None)
    feeder_id_names: dict[str, set[str]] = defaultdict(set)
    feeder_name_ids: dict[str, set[str]] = defaultdict(set)
    hub_id_names: dict[str, set[str]] = defaultdict(set)
    hub_name_ids: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        asset = row.asset
        if asset.feeder_id and asset.feeder_name:
            feeder_id_names[asset.feeder_id].add(asset.feeder_name)
            feeder_name_ids[asset.feeder_name].add(asset.feeder_id)
        if asset.business_hub_id and asset.business_hub_name:
            hub_id_names[asset.business_hub_id].add(asset.business_hub_name)
            hub_name_ids[asset.business_hub_name].add(asset.business_hub_id)

    for row in rows:
        asset = row.asset
        if asset.asset_id is not None and asset_counts[asset.asset_id] > 1:
            findings[row.source_row].append(
                Issue("duplicate_asset_id", "error", "asset_id", "Asset ID is duplicated")
            )
        if asset.feeder_id and len(feeder_id_names[asset.feeder_id]) > 1:
            findings[row.source_row].append(
                Issue(
                    "feeder_id_name_conflict",
                    "warning",
                    "feeder_id",
                    "Feeder ID maps to multiple names",
                )
            )
        if asset.feeder_name and len(feeder_name_ids[asset.feeder_name]) > 1:
            findings[row.source_row].append(
                Issue(
                    "feeder_name_id_conflict",
                    "warning",
                    "feeder_name",
                    "Feeder name maps to multiple IDs",
                )
            )
        if asset.business_hub_id and len(hub_id_names[asset.business_hub_id]) > 1:
            findings[row.source_row].append(
                Issue(
                    "hub_mapping_conflict",
                    "warning",
                    "business_hub_id",
                    "Hub ID maps to multiple names",
                )
            )
        if asset.business_hub_name and len(hub_name_ids[asset.business_hub_name]) > 1:
            findings[row.source_row].append(
                Issue(
                    "hub_mapping_conflict",
                    "warning",
                    "business_hub_name",
                    "Hub name maps to multiple IDs",
                )
            )
    return findings


def prepare_rows(frame: pl.DataFrame) -> list[PreparedRow]:
    """Normalize a Polars frame and add dataset-level validation issues."""

    prepared: list[PreparedRow] = []
    for offset, row in enumerate(frame.iter_rows(named=True), start=2):
        raw_record = _safe_raw_record(row)
        asset, issues = normalize_record(raw_record)
        prepared.append(PreparedRow(offset, raw_record, asset, tuple(issues)))
    relationship_issues = _relationship_issues(prepared)
    return [
        PreparedRow(
            source_row=row.source_row,
            raw_record=row.raw_record,
            asset=row.asset,
            issues=row.issues + tuple(relationship_issues.get(row.source_row, [])),
        )
        for row in prepared
    ]


def _chunks(values: list[dict[str, Any]], size: int = BATCH_SIZE) -> Iterator[list[dict[str, Any]]]:
    for offset in range(0, len(values), size):
        yield values[offset : offset + size]


def _insert_chunks(session: Session, table: type[Any], values: list[dict[str, Any]]) -> None:
    for chunk in _chunks(values):
        session.execute(insert(table), chunk)


def _existing_result(session: Session, source_hash: str) -> IngestResult | None:
    batch = session.scalar(
        select(IngestBatch).where(
            IngestBatch.source_sha256 == source_hash, IngestBatch.status == "completed"
        )
    )
    if batch is None:
        return None
    issue_count = session.query(DataQualityIssue).filter_by(ingest_batch_id=batch.id).count()
    v1_count = session.query(AssetDss).filter_by(ingest_batch_id=batch.id, is_v1_scope=True).count()
    geom_count = (
        session.query(AssetDss)
        .filter(AssetDss.ingest_batch_id == batch.id, AssetDss.geom.is_not(None))
        .count()
    )
    return IngestResult(
        batch_id=batch.id,
        reused=True,
        staged_count=batch.staged_count,
        cleaned_count=batch.cleaned_count,
        invalid_count=batch.invalid_count,
        issue_count=issue_count,
        v1_scope_count=v1_count,
        valid_geometry_count=geom_count,
    )


def ingest_workbook(
    engine: Engine,
    source_path: Path,
    column_map_path: Path,
    *,
    snapshot_date: str = "2026-10-30",
) -> IngestResult:
    """Ingest a workbook once per file hash and return aggregate reconciliation."""

    source_hash = sha256_file(source_path)
    with Session(engine) as session:
        existing = _existing_result(session, source_hash)
        if existing is not None:
            return existing

    frame = read_workbook(source_path, column_map_path)
    rows = prepare_rows(frame)
    batch_id = uuid4()
    issue_values: list[dict[str, Any]] = []
    staging_values: list[dict[str, Any]] = []
    asset_values: list[dict[str, Any]] = []
    invalid_rows: set[int] = set()
    for row in rows:
        staging_values.append(
            {
                "ingest_batch_id": batch_id,
                "source_row": row.source_row,
                "raw_record": row.raw_record,
            }
        )
        asset_values.append(
            {
                **row.asset.as_dict(),
                "ingest_batch_id": batch_id,
                "source_row": row.source_row,
                "raw_record": row.raw_record,
            }
        )
        for issue in row.issues:
            issue_values.append(
                {
                    "ingest_batch_id": batch_id,
                    "source_row": row.source_row,
                    "asset_id": row.asset.asset_id,
                    "rule_id": issue.rule_id,
                    "severity": issue.severity,
                    "field_name": issue.field_name,
                    "detail": issue.detail,
                }
            )
            if issue.severity == "error":
                invalid_rows.add(row.source_row)

    with Session(engine) as session, session.begin():
        session.add(
            IngestBatch(
                id=batch_id,
                source_name=source_path.name,
                source_sha256=source_hash,
                snapshot_date=snapshot_date,
                status="started",
            )
        )
        session.flush()
        _insert_chunks(session, StagingDssRaw, staging_values)
        _insert_chunks(session, AssetDss, asset_values)
        _insert_chunks(session, DataQualityIssue, issue_values)
        batch = session.get(IngestBatch, batch_id)
        if batch is None:
            raise RuntimeError("Ingest batch disappeared during transaction")
        batch.status = "completed"
        batch.staged_count = len(staging_values)
        batch.cleaned_count = len(asset_values)
        batch.invalid_count = len(invalid_rows)
        batch.completed_at = datetime.now(UTC)

    return IngestResult(
        batch_id=batch_id,
        reused=False,
        staged_count=len(staging_values),
        cleaned_count=len(asset_values),
        invalid_count=len(invalid_rows),
        issue_count=len(issue_values),
        v1_scope_count=sum(row.asset.is_v1_scope for row in rows),
        valid_geometry_count=sum(row.asset.geom is not None for row in rows),
    )


def result_json(result: IngestResult) -> str:
    """Serialize aggregate reconciliation without source row content."""

    return json.dumps(
        {
            "batch_id": str(result.batch_id),
            "reused": result.reused,
            "staged_count": result.staged_count,
            "cleaned_count": result.cleaned_count,
            "invalid_count": result.invalid_count,
            "issue_count": result.issue_count,
            "v1_scope_count": result.v1_scope_count,
            "valid_geometry_count": result.valid_geometry_count,
        },
        sort_keys=True,
    )
