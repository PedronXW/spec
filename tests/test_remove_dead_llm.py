"""F-065: stack LLM morta removida."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_dead_llm_stack_is_gone():
    for rel in (
        "app/services/gateway.py",
        "app/services/delivery_agents/smith_llm.py",
        "tests/llm/test_gateway.py",
        "tests/roles/test_smith_llm.py",
    ):
        assert not (ROOT / rel).exists(), rel


def test_orchestrator_uses_smith_deterministic():
    text = (ROOT / "app/services/delivery_agents/orchestrator.py").read_text(
        encoding="utf-8"
    )
    assert "smith_review" in text
    assert "gateway" not in text


def test_stage_models_exist_for_multi_provider():
    from app.config import Settings

    for field in (
        "llm_model_classify",
        "llm_model_analyze",
        "llm_model_implement",
        "llm_model_test",
        "llm_model_review",
    ):
        assert field in Settings.model_fields


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-065-remove-dead-llm.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
