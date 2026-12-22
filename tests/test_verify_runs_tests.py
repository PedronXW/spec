"""Verify: roda pytest de verdade e bloqueia implementação inválida."""

from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState


def _state(impl, tests, acs=("1",)):
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": a, "description": "x"} for a in acs],
        implementation={"files": impl},
        tests={"files": tests},
        status="tests_authored",
    )


def _no_repo(monkeypatch):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)


def test_pytest_runs_and_passes(monkeypatch):
    _no_repo(monkeypatch)
    state = _state(
        [
            {"path": "app/__init__.py", "content": "# pkg\n"},
            {"path": "app/x.py", "content": "X = 1\n"},
        ],
        [
            {
                "path": "tests/test_x.py",
                "content": "from app.x import X\n\ndef test_x():\n    assert X == 1\n",
                "ac_id": "1",
            }
        ],
    )
    results = module._build_results(state)
    assert results[0]["status"] == "ok"


def test_pytest_failure_is_reported(monkeypatch):
    _no_repo(monkeypatch)
    state = _state(
        [{"path": "app/__init__.py", "content": "# pkg\n"}],
        [
            {
                "path": "tests/test_x.py",
                "content": "def test_x():\n    assert False\n",
                "ac_id": "1",
            }
        ],
    )
    results = module._build_results(state)
    assert results[0]["status"] == "fail"


def test_invalid_implementation_is_blocked(monkeypatch):
    _no_repo(monkeypatch)
    state = _state(
        [{"path": "app/x.py", "content": "def broken(:\n"}],
        [
            {
                "path": "tests/test_x.py",
                "content": "def test_x():\n    assert True\n",
                "ac_id": "1",
            }
        ],
    )
    results = module._build_results(state)
    assert results[0]["status"] == "fail"
    assert "implementação inválida" in results[0]["detail"]


def test_identical_duplicate_path_is_deduped(monkeypatch):
    _no_repo(monkeypatch)
    content = "def test_x():\n    assert True\n"
    state = _state(
        [{"path": "tests/test_x.py", "content": content}],
        [{"path": "tests/test_x.py", "content": content, "ac_id": "1"}],
    )
    results = module._build_results(state)
    assert results[0]["status"] == "ok"


def test_divergent_duplicate_paths_are_blocked(monkeypatch):
    _no_repo(monkeypatch)
    state = _state(
        [{"path": "same.py", "content": "x = 1\n"}],
        [
            {
                "path": "same.py",
                "content": "def test_x():\n    assert True\n",
                "ac_id": "1",
            }
        ],
    )
    results = module._build_results(state)
    assert results[0]["status"] == "fail"
    assert "divergente" in results[0]["detail"]
