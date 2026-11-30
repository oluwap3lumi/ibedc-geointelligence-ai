"""Verify chart data comes from governed aggregate results."""

import pytest

from app.ai.query_builder import QuerySpec
from app.ai.tools.chart_generator import run_chart_generator


class SyntheticRunner:
    """Return a known grouped aggregate for contract tests."""

    def __init__(self, *, group_count: int = 1) -> None:
        self.group_count = group_count

    def execute(self, spec: QuerySpec) -> list[dict[str, str | int]]:
        assert spec.group_by == "state" and spec.aggregate == "count"
        return [
            {
                "group": "OYO",
                "value": 5,
                "used": 5,
                "eligible": 5,
                "_total": 5,
                "_used": 5,
                "_groups": self.group_count,
            }
        ]


def test_chart_contains_exact_values_and_source_evidence() -> None:
    raw = '{"chart_type":"bar","group_by":"state","aggregate":"count"}'
    source, chart = run_chart_generator(raw, SyntheticRunner(), ("OYO",))
    assert source.tool == "asset_query"
    assert chart.evidence == source.evidence
    assert chart.ui is not None and chart.ui.chart_spec is not None
    assert chart.ui.chart_spec["points"] == [{"label": "OYO", "value": 5}]
    assert chart.ui.chart_spec["unit"] == "records"


def test_chart_rejects_model_supplied_values_and_incomplete_donut() -> None:
    with pytest.raises(ValueError):
        run_chart_generator(
            '{"chart_type":"bar","group_by":"state","aggregate":"count","values":[100]}',
            SyntheticRunner(),
            ("OYO",),
        )
    with pytest.raises(ValueError, match="requires all groups"):
        run_chart_generator(
            '{"chart_type":"donut","group_by":"state","aggregate":"count"}',
            SyntheticRunner(group_count=2),
            ("OYO",),
        )
