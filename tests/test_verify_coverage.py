"""Verify: cobertura mínima (80%) dos arquivos alterados via cov.json."""

import json
from pathlib import Path

from app.config.settings import Settings
from app.pipeline.nodes import verify as module
from app.pipeline.state import PipelineState


def _state(kind="code", target_files=None) -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        kind=kind,
        target_files=target_files if target_files is not None else ["app/x.py"],
        acceptance_criteria=[{"id": "1", "description": "x"}],
        implementation={"files": [{"path": "app/x.py", "content": "X = 1\n"}]},
        tests={
            "files": [
                {
                    "path": "tests/test_x.py",
                    "content": "from app.x import X\n\ndef test_x():\n    assert X == 1\n",
                    "ac_id": "1",
                }
            ]
        },
        status="tests_authored",
    )


def _write_cov(tmp_path, files, total=90.0):
    report = {
        "files": {
            name: {"summary": {"percent_covered": pct}} for name, pct in files.items()
        },
        "totals": {"percent_covered": total},
    }
    (tmp_path / "cov.json").write_text(json.dumps(report))


def test_coverage_passes_at_or_above_minimum(tmp_path):
    _write_cov(tmp_path, {"app/x.py": 80.0})
    ok, detail = module._coverage_ok(str(tmp_path), _state(), 0.8)
    assert ok is True and detail == ""


def test_coverage_fails_below_minimum(tmp_path):
    _write_cov(tmp_path, {"app/x.py": 40.0})
    ok, detail = module._coverage_ok(str(tmp_path), _state(), 0.8)
    assert ok is False
    assert "app/x.py" in detail and "40.0%" in detail


def test_coverage_missing_file_counts_as_zero(tmp_path):
    _write_cov(tmp_path, {"app/other.py": 95.0})
    ok, _ = module._coverage_ok(str(tmp_path), _state(), 0.8)
    assert ok is False


def test_coverage_ignores_test_only_targets(tmp_path):
    _write_cov(tmp_path, {"app/x.py": 0.0}, total=0.0)
    state = _state(target_files=["tests/test_e2e.py"])
    ok, detail = module._coverage_ok(str(tmp_path), state, 0.8)
    assert ok is True and detail == ""


def test_coverage_without_targets_uses_total(tmp_path):
    _write_cov(tmp_path, {"app/x.py": 95.0}, total=50.0)
    state = _state(target_files=[])
    ok, detail = module._coverage_ok(str(tmp_path), state, 0.8)
    assert ok is False
    assert "total" in detail


def test_coverage_skips_empty_module(tmp_path):
    _write_cov(tmp_path, {"app/x.py": 90.0})
    state = _state(target_files=["app/__init__.py", "app/x.py"])
    state.implementation["files"].append({"path": "app/__init__.py", "content": "# pkg\n"})
    ok, detail = module._coverage_ok(str(tmp_path), state, 0.8)
    assert ok is True and detail == ""


def test_coverage_skips_targets_outside_app(tmp_path):
    _write_cov(tmp_path, {"app/x.py": 0.0})
    state = _state(target_files=["src/feature.py"])
    ok, detail = module._coverage_ok(str(tmp_path), state, 0.8)
    assert ok is True and detail == ""


PROTOCOLS = (
    "from typing import Protocol\n\n"
    "class Loader(Protocol):\n"
    "    def load(self, data: str) -> None:\n"
    "        pass\n\n"
    "class Chunker(Protocol):\n"
    "    def chunk(self, data: str) -> list[str]:\n"
    "        pass\n"
)


def test_interface_module_detection():
    assert module._is_interface_module(PROTOCOLS) is True
    real = "def f():\n    return 1\n"
    assert module._is_interface_module(real) is False


def test_coverage_skips_interface_module(tmp_path):
    _write_cov(tmp_path, {"app/contracts.py": 60.0})
    state = _state(target_files=["app/contracts.py"])
    state.implementation = {
        "files": [{"path": "app/contracts.py", "content": PROTOCOLS}]
    }
    ok, detail = module._coverage_ok(str(tmp_path), state, 0.8)
    assert ok is True and detail == ""


def test_coverage_requires_cov_json(tmp_path):
    ok, detail = module._coverage_ok(str(tmp_path), _state(), 0.8)
    assert ok is False
    assert "cov.json" in detail


def test_coverage_matches_absolute_paths(tmp_path):
    _write_cov(tmp_path, {str(tmp_path / "app/x.py"): 90.0})
    ok, detail = module._coverage_ok(str(tmp_path), _state(), 0.8)
    assert ok is True and detail == ""


def test_build_results_fails_when_coverage_low(monkeypatch, tmp_path):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            sandbox_provider="docker",
            verify_services=True,
            verify_min_coverage=0.8,
        ),
    )

    def fake_run(self, paths, workdir=None, coverage=False, **kwargs):
        assert coverage is True
        _write_cov(Path(workdir), {"app/x.py": 10.0})
        return True, "1 passed"

    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", fake_run)
    monkeypatch.setattr(
        module.DockerSandboxProvider, "_docker", lambda self: object()
    )
    monkeypatch.setattr(module, "validate_compose", lambda tmp: (True, ""))
    monkeypatch.setattr(module, "build_target_image", lambda *a, **k: ("img", ""))
    monkeypatch.setattr(module, "smoke_target", lambda *a, **k: (True, ""))

    class _Stack:
        network_name = "dp-net"
        env = {}

        def start(self):
            return self

        def stop(self):
            pass

    monkeypatch.setattr(module, "ServiceStack", lambda client: _Stack())

    state = _state()
    results = module._build_results(state)

    assert results[0]["status"] == "fail"
    assert "cobertura insuficiente" in results[0]["detail"]


def test_build_results_skips_coverage_without_services(monkeypatch, tmp_path):
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(
        module,
        "get_settings",
        lambda: Settings(
            _env_file=None,
            sandbox_provider="docker",
            verify_services=False,
            verify_min_coverage=0.8,
        ),
    )

    def fake_run(self, paths, workdir=None, coverage=False, **kwargs):
        assert coverage is False
        return True, "1 passed"

    monkeypatch.setattr(module.DockerSandboxProvider, "run_pytest", fake_run)

    results = module._build_results(_state())

    assert results[0]["status"] == "ok"
