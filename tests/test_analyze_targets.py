"""analyze: ACs e tarefas só referenciam os arquivos-alvo da demanda."""

from app.pipeline.nodes import analyze as module
from app.pipeline.state import PipelineState


def _state(target_files) -> PipelineState:
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id="c",
        title="t",
        description="d",
        target_files=target_files,
        status="knowledge_ready",
    )


def _fake_analysis():
    from app.pipeline.state import Analysis

    return Analysis(
        plan="plano",
        acceptance_criteria=[
            {
                "id": "AC-001",
                "description": "x",
                "files": ["docs/README.md", "docs/inventado.md"],
            }
        ],
        tasks=[
            {
                "id": "T-1",
                "ac_ids": ["AC-001"],
                "files": ["docs/README.md", "src/app.py"],
            }
        ],
    )


def test_analyze_filters_files_to_targets(monkeypatch):
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    class FakeLLM:
        def structured_output(self, schema, prompt, **kwargs):
            return _fake_analysis()

    monkeypatch.setattr(module, "LLMService", lambda: FakeLLM())

    out = module.analyze(_state(["docs/README.md"]))

    assert out.acceptance_criteria[0]["files"] == ["docs/README.md"]
    assert out.spec["acceptance_criteria"][0]["files"] == ["docs/README.md"]
    assert out.spec["tasks"][0]["files"] == ["docs/README.md"]


def test_analyze_keeps_files_without_targets(monkeypatch):
    monkeypatch.setattr(module, "persist_status", lambda *a, **k: None)

    class FakeLLM:
        def structured_output(self, schema, prompt, **kwargs):
            return _fake_analysis()

    monkeypatch.setattr(module, "LLMService", lambda: FakeLLM())

    out = module.analyze(_state([]))

    assert "docs/inventado.md" in out.acceptance_criteria[0]["files"]
