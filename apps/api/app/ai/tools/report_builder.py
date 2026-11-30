"""Build a report definition from a governed DSS aggregate."""

from datetime import date
from typing import Literal

from pydantic import Field

from app.ai.envelopes import Contract, Coverage, ToolEnvelope, ToolUI
from app.ai.llm import FunctionTool
from app.ai.query_builder import FieldName, Predicate, QuerySpec
from app.ai.tools.asset_query import AssetQueryRunner, run_asset_query


class ReportRequest(Contract):
    """Allowlisted report parameters without free-form content or file paths."""

    format: Literal["xlsx", "pdf"]
    aggregate: Literal["count", "sum_recorded_rating"]
    group_by: FieldName | None = None
    filters: list[Predicate] = Field(default_factory=list, max_length=8)


class DownloadReference(Contract):
    """Reference returned by an authorized export service after generation."""

    download_url: str = Field(pattern=r"^/api/v1/copilot/exports/[A-Za-z0-9_.-]+$")
    filename: str = Field(pattern=r"^ibedc-[a-z0-9-]+\.(xlsx|pdf)$")


class ReportDefinition(Contract):
    """Report configuration and provenance carried into the export engine."""

    format: Literal["xlsx", "pdf"]
    snapshot_date: date
    states: list[str]
    filters: list[Predicate]
    aggregate: Literal["count", "sum_recorded_rating"]
    group_by: FieldName | None
    sections: list[Literal["summary", "breakdown", "coverage"]]
    coverage: Coverage


REPORT_BUILDER = FunctionTool(
    name="report_builder",
    description=(
        "Prepare an Excel or PDF DSS report definition from a governed record count or "
        "provisional rating aggregate. Select filters and optional grouping. The export "
        "service may attach a download when the requested format is configured."
    ),
    parameters=ReportRequest.model_json_schema(),
)


def run_report_builder(
    arguments: str, runner: AssetQueryRunner, states: tuple[str, ...], snapshot_date: str
) -> tuple[ToolEnvelope, ToolEnvelope]:
    """Assemble the report definition and return its verified query evidence."""

    if len(arguments) > 24_000:
        raise ValueError("Tool input is too large")
    request = ReportRequest.model_validate_json(arguments)
    snapshot = date.fromisoformat(snapshot_date)
    source = run_asset_query(
        QuerySpec(
            filters=request.filters, aggregate=request.aggregate, group_by=request.group_by
        ).model_dump_json(),
        runner,
        states,
    )
    sections: list[Literal["summary", "breakdown", "coverage"]] = ["summary"]
    if request.group_by is not None:
        sections.append("breakdown")
    sections.append("coverage")
    definition = ReportDefinition(
        format=request.format,
        snapshot_date=snapshot,
        states=list(states),
        filters=request.filters,
        aggregate=request.aggregate,
        group_by=request.group_by,
        sections=sections,
        coverage=source.evidence.coverage,
    )
    return source, ToolEnvelope(
        ok=True,
        tool="report_builder",
        summary=f"Report definition prepared. File generation is pending. {source.summary}",
        data=source.data,
        evidence=source.evidence,
        ui=ToolUI(
            export={
                "status": "definition_only",
                "definition": definition.model_dump(mode="json"),
                "download": None,
            }
        ),
        warnings=source.warnings,
    )
