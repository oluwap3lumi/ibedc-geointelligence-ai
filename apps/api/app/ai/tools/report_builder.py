"""Build a report definition from a governed DSS aggregate."""

from datetime import date
from typing import Literal

from pydantic import Field, JsonValue, model_validator

from app.ai.envelopes import Contract, Coverage, ToolEnvelope, ToolUI
from app.ai.llm import FunctionTool
from app.ai.query_builder import FieldName, Predicate, QuerySpec
from app.ai.tools.asset_query import AssetQueryRunner, run_asset_query
from app.services.kpis import CONDITION_VALUES, METERING_VALUES, distribution_from_counts

ReportTemplate = Literal["summary", "condition_metering"]


class ReportRequest(Contract):
    """Allowlisted report parameters without free-form content or file paths."""

    format: Literal["xlsx", "pdf"]
    template: ReportTemplate = "summary"
    aggregate: Literal["count", "sum_recorded_rating"] = "count"
    group_by: FieldName | None = None
    filters: list[Predicate] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def check_template(self) -> "ReportRequest":
        """The executive template owns its PDF format and breakdowns."""

        if self.template == "condition_metering" and (
            self.format != "pdf" or self.aggregate != "count" or self.group_by is not None
        ):
            raise ValueError("Condition and metering requires PDF with fixed count breakdowns")
        return self


class DownloadReference(Contract):
    """Reference returned by an authorized export service after generation."""

    download_url: str = Field(pattern=r"^/api/v1/copilot/exports/[A-Za-z0-9_.-]+$")
    filename: str = Field(pattern=r"^ibedc-[a-z0-9-]+\.(xlsx|pdf)$")


class ReportDefinition(Contract):
    """Report configuration and provenance carried into the export engine."""

    format: Literal["xlsx", "pdf"]
    template: ReportTemplate = "summary"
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
        "provisional rating aggregate. For a combined executive condition and feeder pillar "
        "metering PDF use template condition_metering, format pdf and no grouping. The export "
        "service may attach a download when the requested format is configured."
    ),
    parameters=ReportRequest.model_json_schema(),
)


def _condition_metering(
    request: ReportRequest, runner: AssetQueryRunner, states: tuple[str, ...]
) -> ToolEnvelope:
    sections: dict[str, JsonValue] = {}
    sources: list[ToolEnvelope] = []
    fields: tuple[Literal["condition", "feeder_pillar_metering"], ...] = (
        "condition",
        "feeder_pillar_metering",
    )
    for field, classified in zip(fields, (CONDITION_VALUES, METERING_VALUES), strict=True):
        spec = QuerySpec(filters=request.filters, group_by=field, aggregate="count")
        source = run_asset_query(spec.model_dump_json(), runner, states)
        sources.append(source)
        if source.warnings:
            raise ValueError("Incomplete distribution")
        groups = (source.data.aggregates or {}).get("groups")
        counts = {label: 0 for label in sorted(classified)}
        counts["unknown"] = 0
        for item in groups if isinstance(groups, list) else []:
            if not isinstance(item, dict) or type(value := item.get("value")) is not int:
                raise ValueError("Invalid distribution count")
            group = item.get("group")
            label = group if isinstance(group, str) and group in classified else "unknown"
            counts[label] += value
        metric = distribution_from_counts(counts, field, classified)
        if metric.coverage.eligible != source.data.total_matches:
            raise ValueError("Distribution does not reconcile")
        sections[field] = metric.model_dump(mode="json")
    first, second = sources
    total = first.data.total_matches
    if second.data.total_matches != total:
        raise ValueError("Report distributions do not share a population")
    evidence = first.evidence.model_copy(
        update={
            "query_spec": first.evidence.query_spec.removesuffix(" · Group by condition"),
            "row_count": first.evidence.row_count + second.evidence.row_count,
            "coverage": Coverage(
                used=total,
                total=total,
                note="See separate condition and feeder pillar metering coverage.",
            ),
        }
    )
    return ToolEnvelope(
        ok=True,
        tool="asset_query",
        summary=f"Condition and feeder pillar metering across {total} DSS records.",
        data=first.data.model_copy(update={"aggregates": sections}),
        evidence=evidence,
    )


def run_report_builder(
    arguments: str, runner: AssetQueryRunner, states: tuple[str, ...], snapshot_date: str
) -> tuple[ToolEnvelope, ToolEnvelope]:
    """Assemble the report definition and return its verified query evidence."""

    if len(arguments) > 24_000:
        raise ValueError("Tool input is too large")
    request = ReportRequest.model_validate_json(arguments)
    snapshot = date.fromisoformat(snapshot_date)
    source = (
        _condition_metering(request, runner, states)
        if request.template == "condition_metering"
        else run_asset_query(
            QuerySpec(
                filters=request.filters, aggregate=request.aggregate, group_by=request.group_by
            ).model_dump_json(),
            runner,
            states,
        )
    )
    sections: list[Literal["summary", "breakdown", "coverage"]] = ["summary"]
    if request.group_by is not None or request.template == "condition_metering":
        sections.append("breakdown")
    sections.append("coverage")
    definition = ReportDefinition(
        format=request.format,
        template=request.template,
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
