"""Render an executive PDF from a governed report definition and result."""

from io import BytesIO
from pathlib import Path
from typing import Any

from fpdf import FPDF

from app.ai.envelopes import ToolEnvelope
from app.ai.tools.report_builder import ReportDefinition
from app.services.report_snapshot import ReportSnapshot


def _label(value: Any) -> str:
    if value is None:
        return "Not recorded"
    return str(value).encode("cp1252", errors="replace").decode("cp1252")


def _count_chart(pdf: "ExecutivePDF", groups: list[Any]) -> None:
    entries = [
        (_label(item.get("group")), count)
        for item in groups[:8]
        if isinstance(item, dict) and type(count := item.get("value")) is int and count >= 0
    ]
    if not entries or not (maximum := max(count for _, count in entries)):
        return
    pdf.paragraph("Matched DSS by group", bold=True, size=15)
    if len(groups) > len(entries):
        pdf.paragraph(
            f"Chart shows {len(entries)} groups. See the table for other returned groups."
        )
    pdf.set_font("Helvetica", size=9)
    for label, count in entries:
        y = pdf.get_y()
        pdf.set_x(10)
        pdf.cell(w=55, h=7, text=label[:27])
        pdf.set_fill_color(24, 93, 228)
        pdf.rect(x=67, y=y + 1, w=103 * count / maximum, h=5, style="F")
        pdf.set_xy(173, y)
        pdf.cell(w=26, h=7, text=str(count), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)


class ExecutivePDF(FPDF):
    """Page footer with the source snapshot and page number."""

    def __init__(self, snapshot: str) -> None:
        super().__init__()
        self.snapshot = snapshot
        self.set_auto_page_break(auto=True, margin=20)
        self.core_fonts_encoding = "cp1252"

    def footer(self) -> None:
        """Repeat the snapshot date on every page."""

        self.set_y(-15)
        self.set_font("Helvetica", size=9)
        self.set_text_color(71, 85, 105)
        self.cell(text=f"IBEDC  |  Snapshot {self.snapshot}  |  Page {self.page_no()}")

    def paragraph(self, value: Any, *, bold: bool = False, size: int = 11) -> None:
        """Write a wrapped text block with consistent spacing."""

        self.set_font("Helvetica", style="B" if bold else "", size=size)
        self.set_text_color(15, 23, 42)
        self.multi_cell(w=0, h=6, text=_label(value), new_x="LMARGIN", new_y="NEXT")
        self.ln(2)


def write_pdf(
    path: Path,
    definition: ReportDefinition,
    source: ToolEnvelope,
    snapshot_image: ReportSnapshot | None = None,
) -> None:
    """Write summary, grouped breakdown and calculation notes."""

    snapshot = definition.snapshot_date.isoformat()
    pdf = ExecutivePDF(snapshot)
    pdf.set_title("IBEDC DSS executive report")
    pdf.set_author("IBEDC GeoIntelligence")
    pdf.add_page()
    pdf.paragraph("IBEDC GEOINTELLIGENCE", bold=True)
    title = (
        "Condition and feeder pillar metering"
        if definition.template == "condition_metering"
        else "DSS executive report"
    )
    pdf.paragraph(title, bold=True, size=22)
    pdf.ln(7)
    pdf.paragraph(f"Data snapshot: {snapshot}")
    pdf.paragraph(f"V1 scope: {', '.join(definition.states)}")
    pdf.paragraph("Summary", bold=True, size=15)
    pdf.paragraph(source.summary)
    pdf.paragraph(f"Matched DSS records: {source.data.total_matches}")
    aggregates = source.data.aggregates or {}
    if definition.template == "condition_metering":
        for field, section_title in (
            ("condition", "Equipment condition"),
            ("feeder_pillar_metering", "Feeder pillar metering"),
        ):
            metric = aggregates.get(field)
            if not isinstance(metric, dict):
                raise ValueError("Report is missing a distribution")
            counts, coverage = metric.get("counts"), metric.get("coverage")
            if not isinstance(counts, dict) or not isinstance(coverage, dict):
                raise ValueError("Report is missing counts or coverage")
            pdf.add_page()
            pdf.paragraph(section_title, bold=True, size=17)
            pdf.paragraph(f"Classified records: {coverage['used']} of {coverage['eligible']}")
            _count_chart(
                pdf, [{"group": key.capitalize(), "value": value} for key, value in counts.items()]
            )
            for key, value in counts.items():
                pdf.paragraph(f"{key.capitalize()}: {value}")
            if field == "feeder_pillar_metering":
                pdf.paragraph("This measure describes feeder pillars.")
    groups = aggregates.get("groups")
    if isinstance(groups, list) and groups:
        if definition.aggregate == "count":
            _count_chart(pdf, groups)
        pdf.paragraph("Breakdown", bold=True, size=15)
        pdf.set_font("Helvetica", size=10)
        with pdf.table(col_widths=(4, 2, 1, 1)) as table:
            heading = table.row()
            for title in ("Group", "Result", "Used", "Eligible"):
                heading.cell(title)
            for item in groups:
                if isinstance(item, dict):
                    row = table.row()
                    for key in ("group", "value", "used", "eligible"):
                        row.cell(_label(item.get(key)))
        pdf.ln(5)
    pdf.paragraph("Filters and coverage", bold=True, size=15)
    pdf.paragraph(source.evidence.query_spec)
    pdf.paragraph(source.evidence.coverage.note)
    for warning in source.warnings:
        pdf.paragraph(warning)
    if snapshot_image is not None:
        pdf.add_page()
        pdf.paragraph("Map snapshot", bold=True, size=17)
        pdf.paragraph(
            "Browser-captured reference view. Report figures use the filters listed above."
        )
        if snapshot_image.includes_demo:
            pdf.paragraph("DEMO DATA: illustrative feeder routes and connectivity.", bold=True)
        pdf.image(
            BytesIO(snapshot_image.png),
            x=10,
            y=pdf.get_y(),
            w=190,
            h=190,
            keep_aspect_ratio=True,
        )
    pdf.output(path)
