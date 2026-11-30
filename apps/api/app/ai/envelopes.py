"""Typed evidence and UI contracts for governed Copilot responses."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

ToolName = Literal[
    "asset_query",
    "gis_map_filter",
    "spatial_proximity",
    "data_quality_inspector",
    "chart_generator",
    "report_builder",
]


class Contract(BaseModel):
    """Reject fields outside the versioned contract."""

    model_config = ConfigDict(extra="forbid", strict=True)


class EvidenceCoverage(Contract):
    """Record counts used and eligible for the reported result."""

    used: int = Field(ge=0)
    total: int = Field(ge=0)
    note: str = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def check_counts(self) -> "EvidenceCoverage":
        """Prevent coverage from exceeding its population."""

        if self.used > self.total:
            raise ValueError("Coverage used exceeds total")
        return self


Coverage = EvidenceCoverage


class Evidence(Contract):
    """Human-readable filters and traceable supporting records."""

    query_spec: str = Field(min_length=1, max_length=2000)
    row_count: int = Field(ge=0)
    coverage: Coverage
    record_ids: list[int | str] | None = Field(default=None, max_length=50)


class ToolData(Contract):
    """Bounded result rows and tool-defined summaries."""

    rows: list[dict[str, JsonValue]] | None = Field(default=None, max_length=50)
    aggregates: dict[str, JsonValue] | None = None
    total_matches: int = Field(ge=0)


class ToolUI(Contract):
    """Optional payload slots whose shapes are refined by their tools."""

    chart_spec: dict[str, JsonValue] | None = None
    map_action: dict[str, JsonValue] | None = None
    table: dict[str, JsonValue] | None = None
    export: dict[str, JsonValue] | None = None


class ToolEnvelope(Contract):
    """One governed tool outcome, including calculation evidence."""

    ok: bool
    tool: ToolName
    summary: str = Field(min_length=1, max_length=2000)
    data: ToolData
    evidence: Evidence
    ui: ToolUI | None = None
    warnings: list[str] = Field(default_factory=list, max_length=20)
    error: str | None = Field(default=None, min_length=1, max_length=1000)

    @model_validator(mode="after")
    def check_outcome(self) -> "ToolEnvelope":
        """Require an error for failures and enforce the bounded row contract."""

        if self.ok == (self.error is not None):
            raise ValueError("An error is required exactly when the tool fails")
        if len(self.data.rows or []) > self.data.total_matches:
            raise ValueError("Returned rows exceed total matches")
        return self


class FinalMessage(Contract):
    """Payload of the Copilot final SSE event."""

    text: str = Field(min_length=1, max_length=4000)
    envelopes: list[ToolEnvelope] = Field(default_factory=list, max_length=6)
    suggested_followups: list[str] = Field(default_factory=list, max_length=3)
