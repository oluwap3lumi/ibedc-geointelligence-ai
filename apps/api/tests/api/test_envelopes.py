"""Validate the Copilot response contract with synthetic evidence."""

import pytest
from pydantic import ValidationError

from app.ai.envelopes import Coverage, FinalMessage, ToolData, ToolEnvelope


def test_final_event_round_trips_supported_evidence() -> None:
    message = FinalMessage.model_validate(
        {
            "text": "Two synthetic records matched.",
            "envelopes": [
                {
                    "ok": True,
                    "tool": "asset_query",
                    "summary": "Synthetic fixture results",
                    "data": {"rows": [{"row_id": 1}], "total_matches": 2},
                    "evidence": {
                        "query_spec": "State = Oyo",
                        "row_count": 1,
                        "coverage": {"used": 1, "total": 2, "note": "1 of 2 records"},
                        "record_ids": [1],
                    },
                }
            ],
        }
    )
    assert FinalMessage.model_validate_json(message.model_dump_json()) == message


def test_envelope_bounds_and_failure_requirements() -> None:
    with pytest.raises(ValidationError, match="Coverage used exceeds total"):
        Coverage(used=2, total=1, note="Synthetic")
    with pytest.raises(ValidationError):
        ToolData(rows=[{}] * 51, total_matches=51)
    with pytest.raises(ValidationError, match="error is required"):
        ToolEnvelope.model_validate(
            {
                "ok": False,
                "tool": "asset_query",
                "summary": "Failed",
                "data": {"total_matches": 0},
                "evidence": {
                    "query_spec": "State = Oyo",
                    "row_count": 0,
                    "coverage": {"used": 0, "total": 0, "note": "Unavailable"},
                },
            }
        )
