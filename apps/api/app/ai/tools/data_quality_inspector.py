"""Report stored data-quality flags with scoped evidence."""

from typing import Protocol

from app.ai.envelopes import Coverage, Evidence, ToolData, ToolEnvelope
from app.ai.llm import FunctionTool
from app.ai.query_builder import QUALITY_RULES, QualityMatches, QualitySpec

DATA_QUALITY_INSPECTOR = FunctionTool(
    name="data_quality_inspector",
    description=(
        "Inspect documented DSS flags for missing fields, duplicate IDs, invalid coordinates, "
        "inconsistent classifications or incomplete survey records. Use register_integrity "
        "when asked for missing fields, duplicate IDs and invalid coordinates together. "
        "Returns issue counts and a "
        "capped sample of supporting register row IDs. Does not verify new source data."
    ),
    parameters=QualitySpec.model_json_schema(),
)


class QualityRunner(Protocol):
    """Execute only a validated, named quality check."""

    def inspect_quality(self, spec: QualitySpec) -> QualityMatches:
        """Return scoped issue counts and supporting IDs."""
        ...


def run_data_quality_inspector(
    arguments: str, runner: QualityRunner, states: tuple[str, ...]
) -> ToolEnvelope:
    """Validate a check and format recorded flags as evidence."""

    if len(arguments) > 24_000:
        raise ValueError("Tool input is too large")
    spec = QualitySpec.model_validate_json(arguments)
    query = " · ".join(
        [
            f"V1 states: {', '.join(states)}",
            f"Named check: {spec.check}",
            *(f"{item.field} {item.operator} {', '.join(item.values)}" for item in spec.filters),
        ]
    )
    if len(query) > 2000:
        raise ValueError("Filter description is too large")
    result = runner.inspect_quality(spec)
    issue_count = sum(result.rule_counts.values())
    note = f"{result.eligible} of {result.eligible} filtered rows checked against stored flags."
    affected = result.affected
    return ToolEnvelope(
        ok=True,
        tool="data_quality_inspector",
        summary=f"{issue_count} recorded issues across {affected} affected DSS records.",
        data=ToolData(
            total_matches=affected,
            aggregates={
                "issue_count": issue_count,
                "affected_records": affected,
                "by_rule": {
                    rule: result.rule_counts.get(rule, 0) for rule in QUALITY_RULES[spec.check]
                },
            },
        ),
        evidence=Evidence(
            query_spec=query,
            row_count=len(result.row_ids),
            record_ids=list(result.row_ids),
            coverage=Coverage(used=result.eligible, total=result.eligible, note=note),
        ),
        warnings=["Supporting record IDs were capped."] if affected > len(result.row_ids) else [],
    )
