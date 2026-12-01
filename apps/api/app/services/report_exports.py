"""Generate private, browser-session-bound Copilot exports."""

import hashlib
import hmac
import logging
import os
import re
import secrets
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from app.ai.envelopes import ToolEnvelope
from app.ai.tools.report_builder import DownloadReference, ReportDefinition
from app.services.pdf_reports import write_pdf
from app.services.report_snapshot import ReportSnapshot

logger = logging.getLogger("ibedc.exports")
TTL_SECONDS = 300
MIME_TYPES = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}
TOKEN_PATTERN = re.compile(r"([0-9a-f]{32})\.([0-9]{1,12})\.([0-9a-f]{64})")
ARTIFACT_PATTERN = re.compile(r"[0-9a-f]{32}\.(?:xlsx|pdf|tmp)")


def _sheet(workbook: Workbook, title: str, header: tuple[str, ...]) -> Worksheet:
    sheet: Worksheet = workbook.create_sheet(title)
    sheet.append(header)
    sheet.freeze_panes = "A2"
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for index in range(1, len(header) + 1):
        sheet.column_dimensions[get_column_letter(index)].width = 28
    return sheet


def _append(sheet: Worksheet, *values: Any) -> None:
    sheet.append(values)
    # Force workbook-derived labels to remain literal spreadsheet text.
    for cell in sheet[sheet.max_row]:
        if isinstance(cell.value, str):
            cell.data_type = "s"


def write_workbook(path: Path, definition: ReportDefinition, source: ToolEnvelope) -> None:
    """Write a formatted workbook from the verified source result."""

    workbook = Workbook()
    if workbook.active is not None:
        workbook.remove(workbook.active)
    summary = _sheet(workbook, "Summary", ("Measure", "Value"))
    _append(summary, "Matched DSS records", source.data.total_matches)
    _append(summary, "Measure", definition.aggregate)
    aggregates = source.data.aggregates or {}
    if definition.group_by is None:
        _append(summary, "Result", aggregates.get("value"))
    else:
        breakdown = _sheet(workbook, "Breakdown", ("Group", "Value", "Used", "Eligible"))
        groups = aggregates.get("groups")
        if isinstance(groups, list):
            for item in groups:
                if isinstance(item, dict):
                    _append(
                        breakdown,
                        item.get("group"),
                        item.get("value"),
                        item.get("used"),
                        item.get("eligible"),
                    )
        breakdown.auto_filter.ref = breakdown.dimensions
    notes = _sheet(workbook, "Notes & coverage", ("Item", "Details"))
    notes.column_dimensions["B"].width = 76
    for key, value in (
        ("Snapshot date", definition.snapshot_date.isoformat()),
        ("Generated UTC", datetime.now(UTC).isoformat()),
        ("Filters", source.evidence.query_spec),
        ("Used", source.evidence.coverage.used),
        ("Eligible", source.evidence.coverage.total),
        ("Coverage", source.evidence.coverage.note),
    ):
        _append(notes, key, value)
    for warning in source.warnings:
        _append(notes, "Warning", warning)
    workbook.save(path)
    workbook.close()


class ReportExportStore:
    """Store private reports and issue short-lived signed references."""

    def __init__(self, root: Path, signing_key: str) -> None:
        if len(signing_key.encode()) < 32:
            raise ValueError("Copilot export signing key must be at least 32 bytes")
        self.root = root.resolve()
        self.key = signing_key.encode()

    def _signature(self, file_id: str, expires: int, owner: str) -> str:
        return hmac.new(
            self.key, f"{file_id}.{expires}.{owner}".encode(), hashlib.sha256
        ).hexdigest()

    def generate(
        self,
        definition: ReportDefinition,
        source: ToolEnvelope,
        owner: str,
        snapshot: ReportSnapshot | None = None,
    ) -> DownloadReference:
        """Write only to the configured exports directory."""

        if not owner:
            raise ValueError("Report export requires a browser session")
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        file_id = secrets.token_hex(16)
        path = self.root / f"{file_id}.{definition.format}"
        temporary = self.root / f"{file_id}.tmp"
        try:
            if definition.format == "xlsx":
                write_workbook(temporary, definition, source)
            else:
                write_pdf(temporary, definition, source, snapshot)
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
        expires = int(time.time()) + TTL_SECONDS
        token = f"{file_id}.{expires}.{self._signature(file_id, expires, owner)}"
        logger.info("copilot_export_created", extra={"export_id": file_id})
        return DownloadReference(
            download_url=f"/api/v1/copilot/exports/{token}",
            filename=f"ibedc-dss-report.{definition.format}",
        )

    def resolve(self, token: str, owner: str) -> Path | None:
        """Accept an unexpired signature tied to this browser session."""

        match = TOKEN_PATTERN.fullmatch(token)
        if not match or not owner:
            return None
        file_id, expiry, signature = match.groups()
        expires = int(expiry)
        if expires <= time.time() or not hmac.compare_digest(
            signature, self._signature(file_id, expires, owner)
        ):
            return None
        for extension in MIME_TYPES:
            path = self.root / f"{file_id}.{extension}"
            if path.is_file() and not path.is_symlink():
                logger.info("copilot_export_download", extra={"export_id": file_id})
                return path
        return None

    def prune(self, retention_seconds: int) -> int:
        """Remove old generated artifacts, including orphaned temporary reports."""
        if retention_seconds < TTL_SECONDS * 3:
            raise ValueError("Export retention must allow a grace period after link expiry")
        cutoff = time.time() - retention_seconds
        removed = 0
        try:
            with os.scandir(self.root) as entries:
                for entry in entries:
                    if not ARTIFACT_PATTERN.fullmatch(entry.name):
                        continue
                    try:
                        if (
                            entry.is_file(follow_symlinks=False)
                            and entry.stat(follow_symlinks=False).st_mtime <= cutoff
                        ):
                            (self.root / entry.name).unlink()
                            removed += 1
                    except FileNotFoundError:
                        continue
                    except OSError:
                        logger.warning("copilot_export_cleanup_entry_failed")
        except FileNotFoundError:
            return 0
        except OSError:
            logger.warning("copilot_export_cleanup_failed")
        return removed
