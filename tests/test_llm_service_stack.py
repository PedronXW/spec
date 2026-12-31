"""F-060: fachada única de LLM/telemetria para nodes."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NODES = ROOT / "app" / "pipeline" / "nodes"


def test_llm_repository_and_service_exist():
    from app.repositories.external.llm import LLMRepository
    from app.services.llm import LLMService, LLMUnavailableError

    assert LLMRepository
    assert LLMService
    assert issubclass(LLMUnavailableError, Exception)


def test_observability_service_exposes_tracer():
    from app.services.observability import get_tracer

    assert callable(get_tracer)


def test_nodes_do_not_import_integrations_directly():
    for path in NODES.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "app.repositories.external.llm_client" not in text, path.name
        assert "app.repositories.external.telemetry" not in text, path.name


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-060-llm-single-stack.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
