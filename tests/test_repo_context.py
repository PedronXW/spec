"""AC-001: contexto do repo no implement + degradação sem clone."""

import os
import subprocess
import tempfile
from pathlib import Path

from app.pipeline.nodes import implement as implement_module
from app.pipeline.state import Implementation, PipelineState
from app.repositories.external.context import build_repo_context


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _allowed_dir() -> Path:
    root = Path(tempfile.mkdtemp(dir=os.environ["SCAN_ALLOWED_LOCAL_DIRS"]))
    return root


def test_context_reads_source_and_skips_metadata():
    root = _allowed_dir()
    _write(root / "app" / "main.py", "print('hello')\n")
    _write(root / "README.md", "# hi\n")
    (root / ".git").mkdir()
    _write(root / ".git" / "config", "[core]\n")
    (root / "data.bin").write_bytes(b"\x00\x01\x02")

    ctx = build_repo_context(str(root))

    assert "app/main.py" in ctx
    assert "print('hello')" in ctx
    assert ".git/config" not in ctx
    assert "data.bin" not in ctx


def test_context_respects_bounds():
    root = _allowed_dir()
    for i in range(20):
        _write(root / f"f{i}.py", "x = 1\n" * 50)
    ctx = build_repo_context(str(root), max_files=5, max_chars=300)
    assert len(ctx) <= 300
    assert "f0.py" in ctx
    assert "f5.py" not in ctx


def test_rejects_dangerous_urls():
    for url in ["ext::sh -c id", "file:///etc/passwd", "/etc", "-u"]:
        assert build_repo_context(url) == ""


def test_clone_timeout_returns_empty(monkeypatch):
    def boom(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], 1)

    monkeypatch.setattr(subprocess, "run", boom)
    assert build_repo_context("https://example.invalid/repo") == ""


def test_clone_failure_returns_empty(monkeypatch):
    def boom(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 1, "", "boom")

    monkeypatch.setattr(subprocess, "run", boom)
    assert build_repo_context("https://example.invalid/repo") == ""


def _state() -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        plan="p",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        knowledge={},
        status="analyzed",
    )


def test_implement_includes_repo_context(monkeypatch):
    captured = {}

    class FakeLLM:
        def structured_output(self, schema, prompt, **kwargs):
            captured["prompt"] = prompt
            return Implementation(files=[{"path": "x.py", "content": "x = 1\n"}])

    monkeypatch.setattr(implement_module, "LLMService", lambda: FakeLLM())
    monkeypatch.setattr(implement_module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(implement_module, "_repo_url", lambda state: "/tmp/repo")
    monkeypatch.setattr(
        implement_module, "build_repo_context", lambda url: "REPO_CTX_SENTINEL"
    )

    out = implement_module.implement(_state())

    assert "REPO_CTX_SENTINEL" in captured["prompt"]
    assert out.implementation["files"][0]["path"] == "x.py"


def test_implement_survives_context_failure(monkeypatch):
    captured = {}

    class FakeLLM:
        def structured_output(self, schema, prompt, **kwargs):
            captured["prompt"] = prompt
            return Implementation(files=[{"path": "x.py", "content": "x = 1\n"}])

    monkeypatch.setattr(implement_module, "LLMService", lambda: FakeLLM())
    monkeypatch.setattr(implement_module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(implement_module, "_repo_url", lambda state: None)
    monkeypatch.setattr(implement_module, "build_repo_context", lambda url: "")

    out = implement_module.implement(_state())

    assert out.implementation["files"]
    assert "<repo_context>" in captured["prompt"]
