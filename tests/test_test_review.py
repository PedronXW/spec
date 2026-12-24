"""Gate test_review: bloqueia testes fracos antes do red phase."""

from app.pipeline.nodes import test_review as module
from app.pipeline.state import PipelineState


def _state(spec=None, status="tests_authored") -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "AC-001", "description": "x"}],
        spec=spec if spec is not None else {"test_plan": [{"id": "TC-1", "ac_id": "AC-001"}]},
        tests={
            "files": [
                {
                    "path": "tests/test_x.py",
                    "content": "def test_x():\n    assert False\n",
                    "ac_id": "AC-001",
                }
            ]
        },
        status=status,
    )


def _result(verdict, severities=()):
    return {
        "slug": "tests",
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


def test_false_missing_finding_is_dropped(monkeypatch):
    _persist(monkeypatch)
    monkeypatch.setattr(
        module,
        "_review_tests",
        lambda s: {
            "slug": "tests",
            "verdict": "changes_required",
            "findings": [
                {
                    "severity": "critical",
                    "file": "",
                    "issue": "Test cases for AC-001 are missing",
                    "suggestion": "add tests",
                }
            ],
        },
    )

    out = module.test_review(_state())

    assert out.status == "tests_reviewed"


def test_legacy_without_test_plan_is_skipped(monkeypatch):
    persisted = _persist(monkeypatch)
    monkeypatch.setattr(module, "_review_tests", lambda s: _result("approved"))

    out = module.test_review(_state(spec={}))

    assert out.status == "tests_authored"
    assert persisted == []


def test_approved_tests_advance(monkeypatch):
    persisted = _persist(monkeypatch)
    monkeypatch.setattr(module, "_review_tests", lambda s: _result("approved"))

    out = module.test_review(_state())

    assert out.status == "tests_reviewed"
    assert persisted and persisted[0][0][1] == "tests_reviewed"


def test_blocking_finding_is_advisory(monkeypatch):
    _persist(monkeypatch)
    monkeypatch.setattr(
        module, "_review_tests", lambda s: _result("changes_required", ["high"])
    )

    out = module.test_review(_state())

    assert out.status == "tests_reviewed"


def test_llm_failure_is_advisory(monkeypatch):
    _persist(monkeypatch)

    def boom(state):
        raise RuntimeError("llm fora")

    monkeypatch.setattr(module, "_review_tests", boom)

    out = module.test_review(_state())

    assert out.status == "tests_reviewed"
