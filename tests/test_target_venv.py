"""AC-002: verify executa pytest em venv isolada, com fallback registrado."""

import sys

from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState


class _CP:
    def __init__(self, rc=0, out="", err=""):
        self.returncode = rc
        self.stdout = out
        self.stderr = err


def test_prepare_venv_success(monkeypatch, tmp_path):
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **k: _CP(0))

    python, used, note = module._prepare_venv(str(tmp_path))

    assert used is True
    assert python.endswith(".venv/bin/python")
    assert note == ""
    assert (tmp_path / ".venv" / ".dp-ready").exists()


def test_prepare_venv_failure_falls_back(monkeypatch, tmp_path):
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **k: _CP(1, "", "no venv"))

    python, used, note = module._prepare_venv(str(tmp_path))

    assert used is False
    assert python == sys.executable
    assert note


def test_prepare_venv_installs_target_when_enabled(monkeypatch, tmp_path):
    commands = []

    def fake_run(cmd, *args, **kwargs):
        commands.append(cmd)
        return _CP(0)

    monkeypatch.setattr(module.subprocess, "run", fake_run)

    python, used, note = module._prepare_venv(str(tmp_path), install_target=True)

    assert used is True
    assert note == ""
    assert any("pip" in cmd and "-e" in cmd for cmd in commands)


def test_run_pytest_records_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(
        module, "_prepare_venv", lambda tmp: (sys.executable, False, "fallback: boom")
    )
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **k: _CP(0, "1 passed", ""))

    ok, detail = module._run_pytest(str(tmp_path), ["tests/test_x.py"])

    assert ok is True
    assert "fallback" in detail


def test_build_results_preserves_environment_detail(monkeypatch):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(
        module,
        "_prepare_venv",
        lambda tmp, install_target=False: (sys.executable, False, "fallback: boom"),
    )
    state = PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        implementation={"files": [{"path": "app/__init__.py", "content": "# pkg\n"}]},
        tests={
            "files": [
                {
                    "path": "tests/test_x.py",
                    "content": "def test_x():\n    assert True\n",
                    "ac_id": "1",
                }
            ]
        },
        status="tests_authored",
    )
    results = module._build_results(state)
    assert results[0]["status"] == "ok"
    assert "fallback" in results[0]["detail"]


def test_run_pytest_uses_venv_python(monkeypatch, tmp_path):
    monkeypatch.setattr(module, "_prepare_venv", lambda tmp: ("/fake/python", True, ""))
    seen = {}

    def fake_run(cmd, *args, **kwargs):
        seen["cmd"] = cmd
        return _CP(0, "1 passed", "")

    monkeypatch.setattr(module.subprocess, "run", fake_run)

    ok, detail = module._run_pytest(str(tmp_path), ["tests/test_x.py"])

    assert ok is True
    assert seen["cmd"][0] == "/fake/python"
    assert "venv" in detail
