"""AC-001..003: load_repo_files e retry quando a saída é idêntica ao repo."""

import os
import tempfile
from pathlib import Path

from app.pipeline.nodes import implement as module
from app.pipeline.state import Implementation, PipelineState
from app.repositories.external.context import load_repo_files


def _allowed_root() -> Path:
    return Path(tempfile.mkdtemp(dir=os.environ["SCAN_ALLOWED_LOCAL_DIRS"]))


def test_load_repo_files_local():
    root = _allowed_root()
    (root / "app").mkdir()
    (root / "app" / "x.py").write_text("old\n")

    files = load_repo_files(str(root))

    assert files["app/x.py"] == "old\n"


def test_load_repo_files_invalid_returns_empty():
    assert load_repo_files("ext::sh -c id") == {}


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
        target_files=["app/x.py"],
        kind="code",
        status="analyzed",
    )


def _monkey(monkeypatch, fake):
    monkeypatch.setattr(module, "LLMService", lambda: fake)
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(module, "_repo_url", lambda state: "/repo")
    monkeypatch.setattr(module, "build_repo_context", lambda url: "")
    monkeypatch.setattr(module, "load_repo_files", lambda url: {"app/x.py": "old\n"})


def test_implement_retries_when_identical(monkeypatch):
    class FakeLLM:
        def __init__(self):
            self.calls = []

        def structured_output(self, schema, prompt, **kwargs):
            self.calls.append(prompt)
            if len(self.calls) == 1:
                return Implementation(files=[{"path": "app/x.py", "content": "old\n"}])
            return Implementation(files=[{"path": "app/x.py", "content": "new\n"}])

    fake = FakeLLM()
    _monkey(monkeypatch, fake)

    out = module.implement(_state())

    assert out.implementation["files"][0]["content"] == "new\n"
    assert len(fake.calls) == 2
    assert "idêntica" in fake.calls[1]


def test_implement_does_not_retry_when_changed(monkeypatch):
    class FakeLLM:
        def __init__(self):
            self.calls = 0

        def structured_output(self, schema, prompt, **kwargs):
            self.calls += 1
            return Implementation(files=[{"path": "app/x.py", "content": "new\n"}])

    fake = FakeLLM()
    _monkey(monkeypatch, fake)

    out = module.implement(_state())

    assert out.implementation["files"][0]["content"] == "new\n"
    assert fake.calls == 1
