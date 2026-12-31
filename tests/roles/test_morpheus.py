"""F-027: Morpheus (PlanDAG)."""

import pytest

from app.domain.contracts import ExpectationPack
from app.services.delivery_agents.morpheus import MorpheusError, plan_from_expectation


def _expectation() -> ExpectationPack:
    return ExpectationPack(
        demand_id="d",
        summary="s",
        acceptance_criteria=[
            {"id": "AC-001", "title": "a"},
            {"id": "AC-002", "title": "b", "depends_on": ["AC-001", "AC-999"]},
            {"id": "AC-003", "title": "c"},
        ],
    )


def test_nodes_and_tools():
    plan = plan_from_expectation(
        _expectation(),
        [
            {"id": "TC-1", "ac_id": "AC-001", "test_kind": "structural", "params": {"x": 1}},
            {"id": "TC-2", "ac_id": "AC-002", "test_kind": "e2e"},
            {"id": "TC-3", "ac_id": "AC-003", "test_kind": "behavioral"},
        ],
    )
    by_id = {node.id: node for node in plan.nodes}
    assert set(by_id) == {"T-AC-001", "T-AC-002", "T-AC-003"}
    assert by_id["T-AC-001"].tool == "inspect"
    assert by_id["T-AC-002"].tool == "verify"
    assert by_id["T-AC-003"].tool == "implement"
    assert by_id["T-AC-001"].params == {"x": 1}


def test_dependencies():
    plan = plan_from_expectation(_expectation(), [])
    by_id = {node.id: node for node in plan.nodes}
    assert by_id["T-AC-002"].depends_on == ["T-AC-001"]
    assert by_id["T-AC-002"].acceptance_checks == ["AC-002"]


def test_errors_and_fallback():
    plan = plan_from_expectation(_expectation(), [])
    assert all(node.tool == "implement" for node in plan.nodes)
    ids = [node.id for node in plan.nodes]
    assert len(ids) == len(set(ids))

    with pytest.raises(MorpheusError):
        plan_from_expectation(
            ExpectationPack(demand_id="d", summary="s", acceptance_criteria=[])
        )
