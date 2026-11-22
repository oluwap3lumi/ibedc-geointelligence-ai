"""Known-answer KPI tests on a small synthetic SQL dataset."""

from decimal import Decimal

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.services.kpis import KpiFilters, get_dashboard_breakdowns, get_kpis


def test_kpis_include_unknown_and_coverage() -> None:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                CREATE TABLE asset_dss (
                  state TEXT, region TEXT, business_hub_id TEXT, feeder_id TEXT, feeder_name TEXT,
                  status TEXT, condition TEXT, voltage_level TEXT,
                  feeder_pillar_metering TEXT, rating_mva_unconfirmed NUMERIC
                )
                """
            )
        )
        connection.execute(
            text(
                """
                INSERT INTO asset_dss VALUES
                  ('OYO','R1','H1','F1','Feeder One','active','good','11_kv','metered',0.5),
                  ('OYO','R1','H1','F1','Feeder One','inactive','bad','33_kv','unmetered',0.3),
                  ('OYO','R1','H1','F2','Feeder Two','active','unknown','11_kv','unknown',NULL),
                  ('OSUN','R2','H2','F3','Feeder Three','active','good','11_kv','metered',0.2)
                """
            )
        )
    with Session(engine) as session:
        snapshot = get_kpis(session, KpiFilters(states=("OYO",)))
        breakdowns = get_dashboard_breakdowns(session, KpiFilters(states=("OYO",)))
    engine.dispose()

    assert snapshot.total_dss_records == 3
    assert snapshot.status.counts == {"active": 2, "inactive": 1}
    assert snapshot.condition.counts == {"bad": 1, "good": 1, "unknown": 1}
    assert snapshot.condition.coverage.used == 2
    assert snapshot.condition.coverage.eligible == 3
    assert snapshot.feeder_pillar_metering.counts["unknown"] == 1
    assert snapshot.recorded_transformer_rating.total == Decimal("0.8")
    assert snapshot.recorded_transformer_rating.coverage.used == 2
    assert breakdowns.states[0].total == 3
    assert breakdowns.regions[0].active == 2
    assert breakdowns.feeders[0].key == "F1"
    assert breakdowns.feeders[0].unmetered == 1
    assert breakdowns.feeders[0].metered == 1
    assert breakdowns.feeders[0].unknown_metering == 0
    assert breakdowns.rating_coverage.used == 2
