"""Build chart instructions from a verified grouped DSS aggregate."""

from typing import Literal

from pydantic import Field

from app.ai.envelopes import Contract, ToolEnvelope, ToolUI
from app.ai.llm import FunctionTool
from app.ai.query_builder import FieldName, Predicate, QuerySpec
from app.ai.tools.asset_query import AssetQueryRunner, run_asset_query


class ChartRequest(Contract):
    """Allow the model to select a chart and a grouped query."""

    chart_type: Literal["bar", "donut"]
    group_by: FieldName
    aggregate: Literal["count", "sum_recorded_rating"]
    filters: list[Predicate] = Field(default_factory=list, max_length=8)


class ChartPoint(Contract):
    """One chart category with exact count or decimal-string rating."""

    label: str
    value: int | str | None


class ChartSpec(Contract):
    """Renderer-independent chart payload."""

    type: Literal["bar", "donut"]
    group_by: FieldName
    series_label: str
    unit: str
    points: list[ChartPoint] = Field(max_length=50)
    coverage_note: str
    partial: bool


CHART_GENERATOR = FunctionTool(
    name="chart_generator",
    description=(
        "Build a chart from a new governed grouped asset_query. Choose bar for comparison "
        "or donut for a complete count distribution. Never supply chart labels or numbers."
    ),
    parameters=ChartRequest.model_json_schema(),
)


def run_chart_generator(
    arguments: str, runner: AssetQueryRunner, states: tuple[str, ...]
) -> tuple[ToolEnvelope, ToolEnvelope]:
    """Return source evidence and the derived chart envelope."""

    if len(arguments) > 24_000:
        raise ValueError("Tool input is too large")
    request = ChartRequest.model_validate_json(arguments)
    if request.chart_type == "donut" and request.aggregate != "count":
        raise ValueError("Donut requires a count distribution")
    query = QuerySpec(
        filters=request.filters, group_by=request.group_by, aggregate=request.aggregate
    )
    source = run_asset_query(query.model_dump_json(), runner, states)
    groups = (source.data.aggregates or {}).get("groups")
    if not isinstance(groups, list) or not groups:
        raise ValueError("No chartable groups")
    partial = bool(source.warnings)
    if partial and request.chart_type == "donut":
        raise ValueError("Donut requires all groups")
    points = []
    for group in groups:
        if not isinstance(group, dict):
            raise ValueError("Invalid aggregate group")
        label, value = group.get("group"), group.get("value")
        if label is not None and not isinstance(label, str):
            raise ValueError("Invalid category")
        if request.aggregate == "count":
            if type(value) is not int or value < 0:
                raise ValueError("Invalid count")
        elif value is not None and not isinstance(value, str):
            raise ValueError("Invalid rating sum")
        points.append(
            ChartPoint.model_validate(
                {
                    "label": label if label is not None else "Not recorded",
                    "value": value,
                }
            )
        )
    is_count = request.aggregate == "count"
    chart = ChartSpec(
        type=request.chart_type,
        group_by=request.group_by,
        series_label="DSS records" if is_count else "Recorded transformer rating sum",
        unit="records" if is_count else "Unit unconfirmed",
        points=points,
        coverage_note=source.evidence.coverage.note,
        partial=partial,
    )
    return source, ToolEnvelope(
        ok=True,
        tool="chart_generator",
        summary=f"{chart.series_label} by {request.group_by.replace('_', ' ')}. {source.summary}",
        data=source.data,
        evidence=source.evidence,
        ui=ToolUI(chart_spec=chart.model_dump(mode="json")),
        warnings=source.warnings,
    )
