"""Gate spec_review: bloqueia spec fraca antes de escrever testes."""

from app.pipeline.nodes import spec_review as module
from app.pipeline.state import PipelineState


def _state(spec=None, status="analyzed") -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "AC-001", "description": "x"}],
        spec=spec
        if spec is not None
        else {
            "contract": {"value": 1},
            "test_plan": [
                {"id": "TC-1", "ac_id": "AC-001", "params": {"value": 1}}
            ],
        },
        status=status,
    )


def _result(verdict, severities=()):
    return {
        "slug": "spec",
        "verdict": verdict,
        "findings": [
            {"severity": sev, "file": "", "issue": f"problema {sev}", "suggestion": "corrija"}
            for sev in severities
        ],
    }


def _persist(monkeypatch):
    calls = []
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: calls.append((a, k)))
    return calls


def test_legacy_without_test_plan_is_skipped(monkeypatch):
    persisted = _persist(monkeypatch)
    monkeypatch.setattr(module, "_review_spec", lambda s: _result("approved"))

    out = module.spec_review(_state(spec={}))

    assert out.status == "analyzed"
    assert persisted == []


def test_approved_spec_advances(monkeypatch):
    persisted = _persist(monkeypatch)
    repair = {"calls": 0}
    monkeypatch.setattr(module, "_review_spec", lambda s: _result("approved", ["low"]))
    monkeypatch.setattr(
        module, "_repair_spec", lambda s, e: repair.__setitem__("calls", repair["calls"] + 1) or s
    )

    out = module.spec_review(_state())

    assert out.status == "spec_reviewed"
    assert repair["calls"] == 0
    assert persisted and persisted[0][0][1] == "spec_reviewed"


def test_blocking_finding_repairs_then_approves(monkeypatch):
    _persist(monkeypatch)
    reviews = iter([_result("changes_required", ["high"]), _result("approved")])
    monkeypatch.setattr(module, "_review_spec", lambda s: next(reviews))
    repair = {"calls": 0}

    def fake_repair(state, error):
        repair["calls"] += 1
        return state

    monkeypatch.setattr(module, "_repair_spec", fake_repair)

    out = module.spec_review(_state())

    assert out.status == "spec_reviewed"
    assert repair["calls"] == 1


def test_persistent_blocking_finding_blocks(monkeypatch):
    _persist(monkeypatch)
    monkeypatch.setattr(module, "_review_spec", lambda s: _result("changes_required", ["critical"]))
    repair = {"calls": 0}

    def fake_repair(state, error):
        repair["calls"] += 1
        return state

    monkeypatch.setattr(module, "_repair_spec", fake_repair)

    out = module.spec_review(_state())

    assert out.status == "blocked"
    assert "5 tentativas" in out.blocked_reason
    assert repair["calls"] == 5


def test_llm_failure_is_fail_closed(monkeypatch):
    _persist(monkeypatch)

    def boom(state):
        raise RuntimeError("llm fora")

    monkeypatch.setattr(module, "_review_spec", boom)
    monkeypatch.setattr(module, "_repair_spec", lambda s, e: s)

    out = module.spec_review(_state())

    assert out.status == "blocked"


def test_medium_findings_do_not_block(monkeypatch):
    _persist(monkeypatch)
    monkeypatch.setattr(module, "_review_spec", lambda s: _result("changes_required", ["medium"]))

    out = module.spec_review(_state())

    assert out.status == "spec_reviewed"
