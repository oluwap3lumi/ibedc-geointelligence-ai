"""Phase 1 persistence models for traceable, read-only analytics."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import GeometryPoint4326


class AuditEvent(Base):
    """A sanitized application event for administrative review."""

    __tablename__ = "audit_event"
    __table_args__ = (Index("ix_audit_event_action_id", "action", "id"),)

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    request_ref: Mapped[str] = mapped_column(String(32))
    session_ref: Mapped[str | None] = mapped_column(String(24), index=True)
    actor_role: Mapped[str | None] = mapped_column(String(16))
    action: Mapped[str] = mapped_column(String(20))
    endpoint: Mapped[str] = mapped_column(String(96))
    status_code: Mapped[int] = mapped_column(Integer)
    tool: Mapped[str | None] = mapped_column(String(40))
    row_count: Mapped[int | None] = mapped_column(Integer)
    filters: Mapped[list[str]] = mapped_column(JSONB)


class IngestBatch(Base):
    """One hash-addressed source workbook ingest attempt."""

    __tablename__ = "ingest_batch"
    __table_args__ = (
        CheckConstraint(
            "status IN ('started', 'completed', 'failed')", name="ck_ingest_batch_status"
        ),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    source_name: Mapped[str] = mapped_column(String(255), nullable=False)
    source_sha256: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    snapshot_date: Mapped[str] = mapped_column(String(10), nullable=False, default="2026-10-30")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="started")
    staged_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cleaned_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invalid_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class StagingDssRaw(Base):
    """Unmodified source row represented as header-to-value JSON."""

    __tablename__ = "staging_dss_raw"
    __table_args__ = (
        UniqueConstraint("ingest_batch_id", "source_row", name="uq_staging_batch_source_row"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ingest_batch_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ingest_batch.id", ondelete="RESTRICT"), nullable=False
    )
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_record: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class AssetDss(Base):
    """Cleaned DSS record with raw coordinate traceability."""

    __tablename__ = "asset_dss"
    __table_args__ = (
        UniqueConstraint("ingest_batch_id", "source_row", name="uq_asset_batch_source_row"),
        Index("ix_asset_dss_state", "state"),
        Index("ix_asset_dss_region", "region"),
        Index("ix_asset_dss_business_hub_id", "business_hub_id"),
        Index("ix_asset_dss_feeder_id", "feeder_id"),
        Index("ix_asset_dss_status", "status"),
        Index("ix_asset_dss_condition", "condition"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ingest_batch_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ingest_batch.id", ondelete="RESTRICT"), nullable=False
    )
    source_row: Mapped[int] = mapped_column(Integer, nullable=False)
    asset_id: Mapped[str | None] = mapped_column(String(128))
    asset_type: Mapped[str | None] = mapped_column(Text)
    dss_name: Mapped[str | None] = mapped_column(Text)
    dss_address: Mapped[str | None] = mapped_column(Text)
    owner_site_label: Mapped[str | None] = mapped_column(Text)
    rating_mva_unconfirmed: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    status: Mapped[str | None] = mapped_column(String(16))
    condition: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    feeder_pillar_metering: Mapped[str] = mapped_column(
        String(16), nullable=False, default="unknown"
    )
    meter_number: Mapped[str | None] = mapped_column(Text)
    voltage_level: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    voltage_ratio_raw: Mapped[str | None] = mapped_column(Text)
    state: Mapped[str | None] = mapped_column(String(64))
    region: Mapped[str | None] = mapped_column(String(64))
    business_hub_id: Mapped[str | None] = mapped_column(String(64))
    business_hub_name: Mapped[str | None] = mapped_column(Text)
    feeder_id: Mapped[str | None] = mapped_column(String(128))
    feeder_name: Mapped[str | None] = mapped_column(Text)
    feeder_band: Mapped[str | None] = mapped_column(String(32))
    raw_latitude: Mapped[str | None] = mapped_column(Text)
    raw_longitude: Mapped[str | None] = mapped_column(Text)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(12, 8))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(12, 8))
    geom: Mapped[Any | None] = mapped_column(GeometryPoint4326())
    is_v1_scope: Mapped[bool] = mapped_column(nullable=False, default=False)
    raw_record: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)


class DataQualityIssue(Base):
    """Named validation result tied to a source record where applicable."""

    __tablename__ = "data_quality_issue"
    __table_args__ = (
        CheckConstraint("severity IN ('info', 'warning', 'error')", name="ck_dq_severity"),
        Index("ix_dq_issue_rule", "rule_id"),
        Index("ix_dq_issue_batch_source", "ingest_batch_id", "source_row"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    ingest_batch_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ingest_batch.id", ondelete="RESTRICT"), nullable=False
    )
    source_row: Mapped[int | None] = mapped_column(Integer)
    asset_id: Mapped[str | None] = mapped_column(String(128))
    rule_id: Mapped[str] = mapped_column(String(128), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    field_name: Mapped[str | None] = mapped_column(String(128))
    detail: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
