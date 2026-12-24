"""verify: unit roda no sandbox e e2e roda depois, com serviços."""

from app.config.settings import Settings
from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState


def _state() -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        kind="docs",
        target_files=["docs/README.md"],
        acceptance_criteria=[{"id": "AC-001", "description": "x"}],
        implementation={
            "files": [{"path": "docs/README.md", "content": "# docs\n"}]
        },
        tests={
            "files": [
                {
                    "path": "tests/test_unit.py",
                    "content": "def test_a():\n    assert True\n",
                    "ac_id": "AC-001",
                    "test_kind": "behavioral",
                },
                {
                    "path": "tests/test_e2e.py",
                    "content": "def test_e2e():\n    assert True\n",
                    "ac_id": "AC-001",
                    "test_kind": "e2e",
                },
            ]
        },
        status="implemented",
    )


def _settings(**overrides) -> Settings:
    base = {
        "sandbox_provider": "docker",
        "verify_services": True,
        "verify_build": False,
        "verify_smoke": False,
        "verify_min_coverage": 0,
    }
    base.update(overrides)
    return Settings(_env_file=None, **base)


def _patch(monkeypatch, calls, settings):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(module, "get_settings", lambda: settings)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    def fake_run(self, paths, workdir=None, coverage=False, **kwargs):
        calls.append(list(paths))
        return True, "ok"

    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", fake_run)
    monkeypatch.setattr(module.DockerSandboxProvider, "_docker", lambda self: object())

    class _Stack:
        network_name = "dp-net"
        env = {}

        def start(self):
            return self

        def stop(self):
            pass

    monkeypatch.setattr(module, "ServiceStack", lambda client: _Stack())


def test_unit_then_e2e(monkeypatch):
    calls: list[list[str]] = []
    _patch(monkeypatch, calls, _settings())

    results = module._build_results(_state())

    assert results[0]["status"] == "ok"
    assert calls == [["tests/test_unit.py"], ["tests/test_e2e.py"]]


def test_e2e_requires_services(monkeypatch):
    calls: list[list[str]] = []
    _patch(monkeypatch, calls, _settings(verify_services=False))

    results = module._build_results(_state())

    assert results[0]["status"] == "fail"
    assert "e2e tests require docker + verify_services" in results[0]["detail"]
