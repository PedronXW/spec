"""AC-002: verify usa Docker, falha fechado e só cai no local com opt-in."""

import sys

from app.config.settings import Settings
from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState


class _CP:
    def __init__(self, rc=0, out="", err=""):
        self.returncode = rc
        self.stdout = out
        self.stderr = err


def _state() -> PipelineState:
    return PipelineState(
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


def _no_repo(monkeypatch):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)


def test_verify_uses_docker_when_configured(monkeypatch):
    _no_repo(monkeypatch)
    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(_env_file=None, sandbox_provider="docker", sandbox_image="img"),
    )
    seen = {}

    def fake_run(self, paths, workdir=None, **kwargs):
        seen["paths"] = paths
        seen["workdir"] = workdir
        return True, "1 passed"

    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", fake_run)

    results = module._build_results(_state())

    assert results[0]["status"] == "ok"
    assert "[docker]" in results[0]["detail"]
    assert seen["paths"] == ["tests/test_x.py"]
    assert seen["workdir"]


def test_verify_marks_docker_test_failure(monkeypatch):
    _no_repo(monkeypatch)
    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(_env_file=None, sandbox_provider="docker"),
    )
    monkeypatch.setattr(
        module.DockerSandboxProvider,
        "run_pytest",
        lambda self, paths, workdir=None, **kwargs: (False, "1 failed"),
    )

    results = module._build_results(_state())

    assert results[0]["status"] == "fail"
    assert "1 failed" in results[0]["detail"]
    assert "[docker]" in results[0]["detail"]


def test_verify_fails_closed_when_docker_fails(monkeypatch):
    _no_repo(monkeypatch)
    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(_env_file=None, sandbox_provider="docker"),
    )

    def boom(self, paths, workdir=None, **kwargs):
        raise RuntimeError("no daemon")

    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", boom)

    called = {"local": False}

    def local(*args, **kwargs):
        called["local"] = True
        return _CP(0, "1 passed", "")

    monkeypatch.setattr(module.subprocess, "run", local)

    results = module._build_results(_state())

    assert results[0]["status"] == "fail"
    assert "fallback desabilitado" in results[0]["detail"]
    assert called["local"] is False


def test_verify_falls_back_when_explicitly_enabled(monkeypatch):
    _no_repo(monkeypatch)
    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            sandbox_provider="docker",
            sandbox_fallback_local=True,
        ),
    )

    def boom(self, paths, workdir=None, **kwargs):
        raise RuntimeError("no daemon")

    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", boom)
    monkeypatch.setattr(
        module,
        "_prepare_venv",
        lambda tmp, install_target=False: (sys.executable, False, "fallback: docker"),
    )
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **k: _CP(0, "1 passed", ""))

    results = module._build_results(_state())

    assert results[0]["status"] == "ok"
    assert "[docker fallback: RuntimeError]" in results[0]["detail"]


def test_verify_does_not_use_docker_by_default(monkeypatch):
    _no_repo(monkeypatch)
    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(_env_file=None, sandbox_provider="local"),
    )

    def forbidden(self, paths, workdir=None, **kwargs):
        raise AssertionError("docker não deveria ser usado")

    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", forbidden)
    monkeypatch.setattr(
        module,
        "_prepare_venv",
        lambda tmp, install_target=False: (sys.executable, False, "fallback: local"),
    )
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **k: _CP(0, "1 passed", ""))

    results = module._build_results(_state())

    assert results[0]["status"] == "ok"
