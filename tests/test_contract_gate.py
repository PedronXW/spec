"""Gate determinístico: o organizador (analyze) deve definir contrato/params."""

from app.pipeline.nodes import spec_review as module
from app.pipeline.state import PipelineState


def _state(contract=None, params=None) -> PipelineState:
    case = {"id": "TC-1", "ac_id": "AC-001", "test_kind": "behavioral"}
    if params is not None:
        case["params"] = params
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "AC-001", "description": "x"}],
        spec={"contract": contract or {}, "test_plan": [case]},
        status="analyzed",
    )


def _param_state(contract=None, params=None) -> PipelineState:
    state = _state(contract=contract, params=params)
    state.description = "split documents into chunks with overlap"
    return state


def test_contract_gaps_detected():
    assert module._contract_gaps(_param_state(contract=None, params=None))
    assert module._contract_gaps(_param_state(contract={}, params={}))


def test_contract_and_params_present():
    gaps = module._contract_gaps(
        _param_state(contract={"chunk_size": 800}, params={"input": "x"})
    )
    assert gaps == []


def test_infra_without_params_does_not_require_contract():
    state = _state(contract=None, params=None)
    assert module._contract_gaps(state) == []


def test_spec_review_blocks_missing_contract(monkeypatch):
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(module, "_repair_spec", lambda s, e: s)
    monkeypatch.setattr(
        module, "_review_spec", lambda s: (_ for _ in ()).throw(AssertionError("no llm"))
    )

    out = module.spec_review(_param_state(contract=None, params=None))

    assert out.status == "blocked"
    assert "spec contract is missing" in out.blocked_reason
