"""Verify the report definition only uses validated evidence."""

import pytest

from app.ai.query_builder import QuerySpec
from app.ai.tools.report_builder import run_report_builder


class FixtureRunner:
    """Serve a synthetic grounded count."""

    def execute(self, spec: QuerySpec) -> list[dict[str, int]]:
        assert spec.aggregate == "count"
        return [{"value": 7, "used": 7, "eligible": 7}]


@pytest.mark.parametrize("output_format", ["xlsx", "pdf"])
def test_report_definition_includes_snapshot_and_evidence(output_format: str) -> None:
    source, report = run_report_builder(
        f'{{"format":"{output_format}","aggregate":"count"}}',
        FixtureRunner(),
        ("OYO", "OGUN", "KWARA"),
        "2026-10-30",
    )
    assert source.evidence == report.evidence
    assert report.data.total_matches == 7
    assert report.ui is not None and report.ui.export is not None
    export = report.ui.export
    assert export["status"] == "definition_only"
    assert export["download"] is None
    definition = export["definition"]
    assert isinstance(definition, dict)
    assert definition["snapshot_date"] == "2026-10-30"
    assert definition["format"] == output_format
    assert definition["sections"] == ["summary", "coverage"]


def test_report_rejects_custom_output_paths() -> None:
    with pytest.raises(ValueError):
        run_report_builder(
            '{"format":"xlsx","aggregate":"count","output_path":"report.xlsx"}',
            FixtureRunner(),
            ("OYO",),
            "2026-10-30",
        )
