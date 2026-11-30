"""Produce scoped map highlights from validated register geometry."""

from typing import Protocol

from app.ai.envelopes import Coverage, Evidence, ToolData, ToolEnvelope, ToolUI
from app.ai.llm import FunctionTool
from app.ai.query_builder import MapFilterSpec, MapMatches

GIS_MAP_FILTER = FunctionTool(
    name="gis_map_filter",
    description=(
        "Highlight mappable DSS records matching filters. Returns capped register row IDs and "
        "bounds across all matching valid points. Use for map requests, not distance or topology."
    ),
    parameters=MapFilterSpec.model_json_schema(),
)


class MapFilterRunner(Protocol):
    """Run a validated spatial filter through the restricted reader."""

    def map_filter(self, spec: MapFilterSpec) -> MapMatches:
        """Return scoped map counts and row IDs."""
        ...


def run_gis_map_filter(
    arguments: str, runner: MapFilterRunner, states: tuple[str, ...]
) -> ToolEnvelope:
    """Build a map action and clearly distinguish eligibility from returned IDs."""

    if len(arguments) > 24_000:
        raise ValueError("Tool input is too large")
    spec = MapFilterSpec.model_validate_json(arguments)
    scope = f"V1 states: {', '.join(states)}"
    query = " · ".join(
        [
            scope,
            *(f"{item.field} {item.operator} {', '.join(item.values)}" for item in spec.filters),
        ]
    )
    if len(query) > 2000:
        raise ValueError("Filter description is too large")
    matches = runner.map_filter(spec)
    excluded = matches.total - matches.mappable
    returned = len(matches.row_ids)
    capped = returned < matches.mappable
    return ToolEnvelope(
        ok=True,
        tool="gis_map_filter",
        summary=f"{returned} DSS records available to highlight.",
        data=ToolData(
            total_matches=matches.total,
            aggregates={"mappable": matches.mappable, "excluded_invalid_coordinates": excluded},
        ),
        evidence=Evidence(
            query_spec=query,
            row_count=returned,
            record_ids=list(matches.row_ids),
            coverage=Coverage(
                used=matches.mappable,
                total=matches.total,
                note=f"{matches.mappable} of {matches.total} matched records are mappable. "
                f"{excluded} excluded for invalid or missing coordinates.",
            ),
        ),
        ui=ToolUI(
            map_action={
                "type": "highlight_dss",
                "row_ids": list(matches.row_ids),
                "bounds": list(matches.bounds) if matches.bounds is not None else None,
                "filters": spec.model_dump(mode="json")["filters"],
                "truncated": capped,
            }
        )
        if returned
        else None,
        warnings=["Highlight output was capped. Bounds cover all mappable matches."]
        if capped
        else [],
    )
