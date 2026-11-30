"""Governed DSS asset queries and evidence construction."""

from collections.abc import Mapping, Sequence
from decimal import Decimal
from typing import Protocol

from pydantic import JsonValue

from app.ai.envelopes import Coverage, Evidence, ToolData, ToolEnvelope
from app.ai.llm import FunctionTool
from app.ai.query_builder import QuerySpec

ASSET_QUERY = FunctionTool(
    name="asset_query",
    description=(
        "List or count scoped DSS register rows, or sum positive recorded transformer ratings "
        "with unconfirmed units. Use filters and optional grouping. Do not use for map geometry, "
        "proximity, loading estimates, ownership KPIs, or data quality issues."
    ),
    parameters=QuerySpec.model_json_schema(),
)


class AssetQueryRunner(Protocol):
    """Execute only a validated query specification."""

    def execute(self, spec: QuerySpec) -> Sequence[Mapping[str, JsonValue | Decimal]]:
        """Return bounded rows and internal evidence counts."""
        ...


def run_asset_query(
    arguments: str, runner: AssetQueryRunner, states: tuple[str, ...]
) -> ToolEnvelope:
    """Validate arguments and build evidence from database results."""

    if len(arguments) > 24_000:
        raise ValueError("Tool input is too large")
    spec = QuerySpec.model_validate_json(arguments)
    filters = [f"{item.field} {item.operator} {', '.join(item.values)}" for item in spec.filters]
    scope = f"V1 states: {', '.join(states)}"
    query = " · ".join([scope, *filters, *([f"Group by {spec.group_by}"] if spec.group_by else [])])
    if len(query) > 2000:
        raise ValueError("Filter description is too large")
    results = runner.execute(spec)
    first = results[0] if results else {}
    total = _evidence_count(first.get("_total", first.get("eligible", 0)))
    used = _evidence_count(first.get("_used", first.get("used", total)))
    rows = [
        {
            key: str(value) if isinstance(value, Decimal) else value
            for key, value in row.items()
            if not key.startswith("_")
        }
        for row in results
    ]
    group_rows: list[JsonValue] = [row for row in rows]
    listing = spec.aggregate is None
    grouped = spec.group_by is not None
    warnings = []
    if listing and total > len(rows):
        warnings.append("Record output was capped.")
    if grouped and _evidence_count(first.get("_groups", 0)) > len(rows):
        warnings.append("Group output was capped.")
    coverage_note = (
        f"{used} of {total} matched records have a usable recorded rating. Unit unconfirmed."
        if spec.aggregate == "sum_recorded_rating"
        else f"{used} of {total} matched register records counted."
    )
    if spec.aggregate == "sum_recorded_rating" and not grouped and rows:
        value = rows[0]["value"]
        summary = (
            f"Recorded rating sum: {value} (unit unconfirmed)."
            if value is not None
            else ("No usable recorded ratings matched.")
        )
    else:
        summary = f"{total} DSS records matched."
        if listing or grouped:
            summary += f" Showing {len(rows)} {'groups' if grouped else 'records'}."
    return ToolEnvelope(
        ok=True,
        tool="asset_query",
        summary=summary,
        data=ToolData(
            rows=rows if listing else None,
            aggregates={"groups": group_rows}
            if grouped
            else (rows[0] if rows and not listing else None),
            total_matches=total,
        ),
        evidence=Evidence(
            query_spec=query,
            row_count=len(rows),
            coverage=Coverage(used=used, total=total, note=coverage_note),
            record_ids=[
                row_id
                for row in rows
                if isinstance(row_id := row.get("row_id"), int) and not isinstance(row_id, bool)
            ]
            if listing
            else None,
        ),
        warnings=warnings,
    )


def _evidence_count(value: object) -> int:
    """Read a PostgreSQL count without accepting non-integral values."""

    if isinstance(value, int) or isinstance(value, Decimal) and value == value.to_integral_value():
        return int(value)
    raise ValueError("Invalid evidence count")
