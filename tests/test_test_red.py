"""Red/seal: testes falham sem implementação, hash selado e anti-weakening."""

from app.pipeline.nodes import test_red as module
from app.pipeline.nodes import verify as verify_module
from app.pipeline.seal import tests_hash as _tests_hash
from app.pipeline.state import PipelineState


def _state(test_plan: bool = True) -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        implementation={"files": []},
        tests={
            "files": [
                {
                    "path": "tests/test_x.py",
                    "content": "def test_x():\n    assert False\n",
                    "ac_id": "1",
                    "case_id": "TC-001",
                }
            ]
        },
        spec={"test_plan": [{"id": "TC-001", "ac_id": "1"}]} if test_plan else {},
        status="tests_authored",
    )


def test_red_seals_when_all_fail(monkeypatch):
    monkeypatch.setattr(
        verify_module,
        "_build_results",
        lambda state, red_only=False: [
            {"ac_id": "1", "status": "fail", "detail": "ImportError"}
        ],
    )
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    out = module.test_red(_state())

    assert out.status == "tests_red"
    assert out.test_seal == _tests_hash(_state().tests)
    assert out.red_evidence["bruto_results"][0]["status"] == "fail"


def test_red_rejects_vacuous_and_repairs(monkeypatch):
    calls = {"repair": 0}
    monkeypatch.setattr(
        verify_module,
        "_build_results",
        lambda state, red_only=False: [{"ac_id": "1", "status": "ok", "detail": "ok"}],
    )

    def repair(state, repair_error=None):
        calls["repair"] += 1
        return state

    monkeypatch.setattr(module, "test_author", repair)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    out = module.test_red(_state())

    assert out.status == "blocked"
    assert calls["repair"] == 5


def test_legacy_without_test_plan_only_seals():
    out = module.test_red(_state(test_plan=False))
    assert out.status == "tests_authored"
    assert out.test_seal == _tests_hash(_state().tests)


def test_anti_weakening_blocks_changed_tests(monkeypatch):
    monkeypatch.setattr(verify_module, "_repo_url", lambda s: None)
    state = _state()
    state.test_seal = "hash-diferente"
    results = verify_module._build_results(state)
    assert results[0]["status"] == "fail"
    assert "alterados" in results[0]["detail"]


def test_hash_stable_and_sensitive():
    a = _tests_hash(_state().tests)
    b = _tests_hash(_state().tests)
    assert a == b
    other = _state()
    other.tests["files"][0]["content"] = "def test_x():\n    assert True\n"
    assert _tests_hash(other.tests) != a
