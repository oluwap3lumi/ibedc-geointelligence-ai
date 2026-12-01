"""Schema contract tests that do not require private data or a database."""

from app.db.base import Base
from app.db.models import AssetDss, DataQualityIssue, IngestBatch, StagingDssRaw


def test_application_tables_are_registered() -> None:
    assert set(Base.metadata.tables) == {
        "asset_dss",
        "audit_event",
        "data_quality_issue",
        "ingest_batch",
        "staging_dss_raw",
    }


def test_traceability_and_geometry_columns_exist() -> None:
    assert {"source_row", "ingest_batch_id", "raw_record"} <= set(
        StagingDssRaw.__table__.columns.keys()
    )
    assert {
        "source_row",
        "ingest_batch_id",
        "raw_latitude",
        "raw_longitude",
        "geom",
    } <= set(AssetDss.__table__.columns.keys())
    assert "source_sha256" in IngestBatch.__table__.columns
    assert {"rule_id", "severity", "source_row"} <= set(DataQualityIssue.__table__.columns.keys())
