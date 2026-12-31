"""F-026: Oráculo (ExpectationPack)."""

import pytest

from app.domain.contracts import ExpectationPack
from app.pipeline.state import PipelineState
from app.services.delivery_agents.oracle import OracleError, expectation_from_state


def _state(**overrides) -> PipelineState:
    data = {
        "demand_id": "d1",
        "project_id": "p1",
        "company_id": "c1",
        "title": "Feature",
        "description": "desc",
        "plan": "implement feature",
        "acceptance_criteria": [
            {"id": "AC-001", "title": "login", "description": "user logs in"}
        ],
        "spec": {"contract": {"chunk_size": 500}, "risks": ["latency"]},
        "knowledge": {
            "capabilities": {"autonomous": False},
            "artifact_language": "pt",
            "require_spec_approval": True,
        },
    }
    data.update(overrides)
    return PipelineState(**data)


def test_pack_from_state():
    pack = expectation_from_state(_state())
    assert isinstance(pack, ExpectationPack)
    assert pack.demand_id == "d1"
    assert pack.summary == "implement feature"
    assert pack.acceptance_criteria == [
        {"id": "AC-001", "title": "login", "description": "user logs in"}
    ]


def test_policies():
    pack = expectation_from_state(_state())
    assert pack.policies["capabilities"]["autonomous"] is False
    assert pack.policies["capabilities"]["assist"] is True
    assert pack.policies["artifact_language"] == "pt"
    assert pack.policies["require_spec_approval"] is True
    assert pack.policies["merge_policy"] == "manual"


def test_derived_and_error():
    pack = expectation_from_state(_state())
    assert pack.definition_of_done == ["AC-001: login"]
    assert pack.contracts == {"chunk_size": 500}
    assert pack.risks == ["latency"]

    with pytest.raises(OracleError):
        expectation_from_state(
            _state(acceptance_criteria=[], spec={}, plan="x")
        )
