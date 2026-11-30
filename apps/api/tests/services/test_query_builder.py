"""Offline checks for the Copilot query contract and bound parameters."""

import pytest
from pydantic import ValidationError

from app.ai.query_builder import Predicate, QuerySpec, ReadOnlyQueryRunner, build_query
from app.core.config import Settings


@pytest.mark.parametrize(
    "payload",
    [
        {"sql": "SELECT 1"},
        {"group_by": "raw_record", "aggregate": "count"},
        {"filters": [{"field": "status", "operator": "like", "values": ["active"]}]},
        {"limit": 51},
    ],
)
def test_invalid_query_shapes_are_rejected(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        QuerySpec.model_validate(payload)


def test_filter_values_are_bound_and_scope_is_independent() -> None:
    label = "O'Brien synthetic hub"
    spec = QuerySpec(filters=[Predicate(field="region", operator="eq", values=[label])])
    compiled = build_query(spec, ("OYO", "OGUN", "KWARA")).compile()
    assert label not in str(compiled)
    assert label in compiled.params.values()
    assert ["OYO", "OGUN", "KWARA"] in compiled.params.values()
    assert "raw_record" not in str(compiled)


def test_query_rejects_out_of_scope_state() -> None:
    spec = QuerySpec(filters=[Predicate(field="state", operator="eq", values=["OSUN"])])
    with pytest.raises(ValueError, match="outside"):
        build_query(spec, ("OYO", "OGUN", "KWARA"))


def test_runner_requires_separate_database_configuration() -> None:
    with pytest.raises(RuntimeError, match="COPILOT_DATABASE_URL"):
        ReadOnlyQueryRunner.from_settings(Settings(copilot_database_url=None))
