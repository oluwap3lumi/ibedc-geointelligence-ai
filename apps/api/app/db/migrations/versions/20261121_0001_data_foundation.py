"""Create the Phase 1 traceable data foundation.

Revision ID: 20261121_0001
Revises: none
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from app.db.types import GeometryPoint4326

revision: str = "20261121_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create PostGIS and Phase 1 tables/indexes."""

    op.execute(sa.text("CREATE EXTENSION IF NOT EXISTS postgis"))
    op.create_table(
        "ingest_batch",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_name", sa.String(length=255), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("snapshot_date", sa.String(length=10), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("staged_count", sa.Integer(), nullable=False),
        sa.Column("cleaned_count", sa.Integer(), nullable=False),
        sa.Column("invalid_count", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(
            "status IN ('started', 'completed', 'failed')", name="ck_ingest_batch_status"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_sha256"),
    )
    op.create_table(
        "staging_dss_raw",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("ingest_batch_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.Column("raw_record", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["ingest_batch_id"], ["ingest_batch.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ingest_batch_id", "source_row", name="uq_staging_batch_source_row"),
    )
    op.create_table(
        "asset_dss",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("ingest_batch_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_row", sa.Integer(), nullable=False),
        sa.Column("asset_id", sa.String(length=128)),
        sa.Column("asset_type", sa.Text()),
        sa.Column("dss_name", sa.Text()),
        sa.Column("dss_address", sa.Text()),
        sa.Column("owner_site_label", sa.Text()),
        sa.Column("rating_mva_unconfirmed", sa.Numeric(18, 6)),
        sa.Column("status", sa.String(length=16)),
        sa.Column("condition", sa.String(length=16), nullable=False),
        sa.Column("feeder_pillar_metering", sa.String(length=16), nullable=False),
        sa.Column("meter_number", sa.Text()),
        sa.Column("voltage_level", sa.String(length=16), nullable=False),
        sa.Column("voltage_ratio_raw", sa.Text()),
        sa.Column("state", sa.String(length=64)),
        sa.Column("region", sa.String(length=64)),
        sa.Column("business_hub_id", sa.String(length=64)),
        sa.Column("business_hub_name", sa.Text()),
        sa.Column("feeder_id", sa.String(length=128)),
        sa.Column("feeder_name", sa.Text()),
        sa.Column("feeder_band", sa.String(length=32)),
        sa.Column("raw_latitude", sa.Text()),
        sa.Column("raw_longitude", sa.Text()),
        sa.Column("latitude", sa.Numeric(12, 8)),
        sa.Column("longitude", sa.Numeric(12, 8)),
        sa.Column("geom", GeometryPoint4326()),
        sa.Column("is_v1_scope", sa.Boolean(), nullable=False),
        sa.Column("raw_record", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["ingest_batch_id"], ["ingest_batch.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("ingest_batch_id", "source_row", name="uq_asset_batch_source_row"),
    )
    for field in ("state", "region", "business_hub_id", "feeder_id", "status", "condition"):
        op.create_index(f"ix_asset_dss_{field}", "asset_dss", [field])
    op.create_index("ix_asset_dss_geom", "asset_dss", ["geom"], postgresql_using="gist")
    op.create_table(
        "data_quality_issue",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("ingest_batch_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("source_row", sa.Integer()),
        sa.Column("asset_id", sa.String(length=128)),
        sa.Column("rule_id", sa.String(length=128), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("field_name", sa.String(length=128)),
        sa.Column("detail", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("severity IN ('info', 'warning', 'error')", name="ck_dq_severity"),
        sa.ForeignKeyConstraint(["ingest_batch_id"], ["ingest_batch.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_dq_issue_rule", "data_quality_issue", ["rule_id"])
    op.create_index(
        "ix_dq_issue_batch_source",
        "data_quality_issue",
        ["ingest_batch_id", "source_row"],
    )


def downgrade() -> None:
    """Remove Phase 1 tables while leaving the shared PostGIS extension installed."""

    op.drop_table("data_quality_issue")
    op.drop_table("asset_dss")
    op.drop_table("staging_dss_raw")
    op.drop_table("ingest_batch")
