"""F-031: orquestrador v1."""

import pytest

from app.pipeline.state import PipelineState
from app.services.delivery_agents.orchestrator import OrchestratorError, run_delivery


def _state(**overrides) -> PipelineState:
    data = {
        "demand_id": "d",
        "project_id": "p",
        "company_id": "c",
        "title": "t",
        "description": "d",
        "plan": "plan",
        "acceptance_criteria": [{"id": "AC-001", "title": "a"}],
        "spec": {"contract": {"x": 1}, "test_plan": [{"id": "TC-1", "ac_id": "AC-001", "test_kind": "behavioral"}]},
        "target_files": ["app/x.py"],
        "implementation": {"files": [{"path": "app/x.py", "content": "X = 1\n"}]},
        "knowledge": {"capabilities": {}, "artifact_language": "en"},
    }
    data.update(overrides)
    return PipelineState(**data)


def test_run_delivery_applies(tmp_path):
    result = run_delivery(_state(), tmp_path)
    assert result.verdict.status == "approved"
    assert result.expectation.demand_id == "d"
    assert [node.id for node in result.plan.nodes] == ["T-AC-001"]
    assert result.applied == ["app/x.py"]
    assert (tmp_path / "app" / "x.py").read_text() == "X = 1\n"


def test_blocked_does_not_apply(tmp_path):
    result = run_delivery(
        _state(implementation={"files": [{"path": "app/x.py", "content": "def broken(:\n"}]}),
        tmp_path,
    )
    assert result.verdict.status == "changes_required"
    assert result.applied == []
    assert not (tmp_path / "app" / "x.py").exists()


def test_missing_implementation(tmp_path):
    with pytest.raises(OrchestratorError):
        run_delivery(_state(implementation={}), tmp_path)
