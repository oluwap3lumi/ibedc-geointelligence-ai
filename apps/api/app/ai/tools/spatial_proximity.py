"""Governed nearest-DSS and radius queries."""

from typing import Protocol

from app.ai.envelopes import Coverage, Evidence, ToolData, ToolEnvelope
from app.ai.llm import FunctionTool
from app.ai.query_builder import (
    AssetOrigin,
    HubOrigin,
    OriginUnavailable,
    ProximityMatches,
    ProximitySpec,
)

SPATIAL_PROXIMITY = FunctionTool(
    name="spatial_proximity",
    description=(
        "Find nearest valid-coordinate DSS records from a WGS84 point or exact V1 asset ID. "
        "Use radius_metres for a radius search. Hub identifiers require an authoritative location, "
        "which is unavailable. Distances are geodesic in metres."
    ),
    parameters=ProximitySpec.model_json_schema(),
)


class ProximityRunner(Protocol):
    """Execute a bounded proximity specification."""

    def proximity(self, spec: ProximitySpec) -> ProximityMatches:
        """Return scoped targets and coverage counts."""
        ...


def run_spatial_proximity(
    arguments: str, runner: ProximityRunner, states: tuple[str, ...]
) -> ToolEnvelope:
    """Validate inputs and convert query output to a coverage-backed envelope."""

    if len(arguments) > 24_000:
        raise ValueError("Tool input is too large")
    spec = ProximitySpec.model_validate_json(arguments)
    if isinstance(spec.origin, HubOrigin):
        raise OriginUnavailable("Hub coordinates are unavailable. Supply a point or DSS asset ID.")
    origin = (
        f"Asset ID {spec.origin.asset_id} (origin excluded)"
        if isinstance(spec.origin, AssetOrigin)
        else f"Point ({spec.origin.longitude}, {spec.origin.latitude})"
    )
    mode = (
        f"Radius {spec.radius_metres:g} metres" if spec.radius_metres is not None else "Nearest DSS"
    )
    query = " · ".join(
        [
            f"V1 states: {', '.join(states)}",
            origin,
            mode,
            *(f"{item.field} {item.operator} {', '.join(item.values)}" for item in spec.filters),
        ]
    )
    if len(query) > 2000:
        raise ValueError("Filter description is too large")
    result = runner.proximity(spec)
    warnings = (
        ["Nearest-record output was capped."] if result.total_matches > len(result.rows) else []
    )
    return ToolEnvelope(
        ok=True,
        tool="spatial_proximity",
        summary=f"{result.total_matches} DSS records matched. Showing {len(result.rows)}.",
        data=ToolData(
            rows=[row.model_dump(mode="json") for row in result.rows],
            total_matches=result.total_matches,
        ),
        evidence=Evidence(
            query_spec=query,
            row_count=len(result.rows),
            record_ids=[row.row_id for row in result.rows],
            coverage=Coverage(
                used=result.mappable,
                total=result.eligible,
                note=f"{result.mappable} of {result.eligible} filtered targets were mappable. "
                "Distances are in metres.",
            ),
        ),
        warnings=warnings,
    )
