"""AC-001..004: install fatal, suíte completa, fallback e AC sem teste."""

from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState
from app.repositories.external.sandbox import _pytest_command


def _state(kind="code", tests=None) -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        kind=kind,
        acceptance_criteria=[{"id": "1", "description": "x"}],
        implementation={"files": [{"path": "app/__init__.py", "content": "# pkg\n"}]},
        tests={"files": tests or []},
        status="tests_authored",
    )


def _no_repo(monkeypatch):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)


def test_pytest_command_installs_target_without_ignore():
    command = _pytest_command([])
    assert "|| true" not in command
    assert "pip install" in command
    assert ".venv" not in command
    nested = _pytest_command(["tests/test_x.py"])
    assert "tests/test_x.py" in nested


def test_full_suite_failure_blocks_all(monkeypatch):
    _no_repo(monkeypatch)
    tests = [
        {
            "path": "tests/test_x.py",
            "content": "def test_x():\n    assert False\n",
            "ac_id": "1",
        }
    ]

    results = module._build_results(_state(tests=tests))

    assert results[0]["status"] == "fail"
    assert "unit test suite failed" in results[0]["detail"]


def test_code_fallback_is_rejected(monkeypatch):
    _no_repo(monkeypatch)
    state = _state(
        tests=[
            {
                "path": "tests/test_x.py",
                "content": "def test_x():\n    assert True\n",
                "ac_id": "1",
            }
        ]
    )
    state.tests["fallback"] = True

    results = module._build_results(state)

    assert results[0]["status"] == "fail"
    assert "fallback" in results[0]["detail"]


def test_docs_fallback_is_allowed(monkeypatch):
    _no_repo(monkeypatch)
    state = _state(
        kind="docs",
        tests=[
            {
                "path": "tests/test_x.py",
                "content": "def test_x():\n    assert True\n",
                "ac_id": "1",
            }
        ],
    )
    state.tests["fallback"] = True

    results = module._build_results(state)

    assert results[0]["status"] == "ok"


def test_ac_without_test_fails(monkeypatch):
    _no_repo(monkeypatch)
    tests = [
        {
            "path": "tests/test_x.py",
            "content": "def test_x():\n    assert True\n",
            "ac_id": "2",
        }
    ]

    results = module._build_results(_state(tests=tests))

    assert results[0]["status"] == "fail"
    assert "sem teste associado" in results[0]["detail"]
