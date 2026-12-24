"""Verify: testes selados nunca são regerados; só a implementação é reparada."""

from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState


def _state(test_seal="") -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "AC-001", "description": "x"}],
        test_seal=test_seal,
        status="implemented",
    )


def _patch(monkeypatch, detail):
    monkeypatch.setattr(
        module,
        "_build_results",
        lambda state: [{"ac_id": "AC-001", "status": "fail", "detail": detail}],
    )
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    calls = {"tests": 0, "impl": 0}

    def repair_tests(state, error):
        calls["tests"] += 1
        return state

    def repair_impl(state, error):
        calls["impl"] += 1
        return state

    monkeypatch.setattr(module, "_repair_tests", repair_tests)
    monkeypatch.setattr(module, "_repair_impl", repair_impl)
    return calls


def test_sealed_tests_are_not_regenerated(monkeypatch):
    calls = _patch(monkeypatch, "ImportError: cannot import name X")

    out = module.verify(_state(test_seal="hash"))

    assert out.status == "blocked"
    assert calls == {"tests": 0, "impl": 8}


def test_unsealed_tests_can_be_repaired(monkeypatch):
    calls = _patch(monkeypatch, "ImportError: cannot import name X")

    module.verify(_state(test_seal=""))

    assert calls == {"tests": 8, "impl": 0}
