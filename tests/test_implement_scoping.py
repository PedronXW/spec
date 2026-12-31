"""Implement: escopo por caminhos da demanda e dedupe por caminho."""

from app.pipeline.nodes import implement as module
from app.pipeline.state import Implementation, PipelineState


def _state(description: str) -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description=description,
        plan="p",
        acceptance_criteria=[{"id": "1", "description": "x"}],
        knowledge={},
        status="analyzed",
    )


def _run(monkeypatch, result, description):
    class FakeLLM:
        def structured_output(self, schema, prompt, **kwargs):
            return result

    monkeypatch.setattr(module, "LLMService", lambda: FakeLLM())
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)
    monkeypatch.setattr(module, "_repo_url", lambda state: None)
    monkeypatch.setattr(module, "build_repo_context", lambda url: "")
    return module.implement(_state(description)).implementation["files"]


def test_implementation_is_scoped_to_demand_paths(monkeypatch):
    result = Implementation(
        files=[
            {"path": "app/db.py", "content": "X = 1\n"},
            {"path": "app/ingest.py", "content": "Y = 2\n"},
        ]
    )
    files = _run(monkeypatch, result, "Rewrite app/db.py. Do not modify other files.")
    assert [f["path"] for f in files] == ["app/db.py"]


def test_wrong_path_is_rejected(monkeypatch):
    result = Implementation(files=[{"path": "app/api.py", "content": "X = 1\n"}])
    files = _run(monkeypatch, result, "Rewrite ONLY app/api/main.py.")
    assert files == []


def test_duplicate_paths_keep_last_version(monkeypatch):
    result = Implementation(
        files=[
            {"path": "app/db.py", "content": "X = 1\n"},
            {"path": "app/db.py", "content": "X = 2\n"},
        ]
    )
    files = _run(monkeypatch, result, "Rewrite app/db.py.")
    assert len(files) == 1
    assert files[0]["content"] == "X = 2\n"


def test_without_paths_keeps_all(monkeypatch):
    result = Implementation(
        files=[
            {"path": "app/a.py", "content": "A = 1\n"},
            {"path": "app/b.py", "content": "B = 2\n"},
        ]
    )
    files = _run(monkeypatch, result, "Implement the feature.")
    assert {f["path"] for f in files} == {"app/a.py", "app/b.py"}
