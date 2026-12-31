"""Testes da S005 — Esteira LangGraph (classify/knowledge)."""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register(email="owner@acme.com", password="Str0ngPass!x", company="Acme"):
    return client.post(
        "/auth/register",
        json={"email": email, "password": password, "company_name": company},
    )


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _owner():
    resp = _register()
    assert resp.status_code == 200, resp.text
    return resp.json()


def _project(owner, repo_url, name="Core"):
    resp = client.post(
        "/projects",
        json={"name": name, "repo_url": repo_url, "type": "dev"},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _demand(owner, project_id, title="Implementar X", kind="code"):
    resp = client.post(
        "/demands",
        json={"title": title, "description": "desc", "project_id": project_id, "kind": kind},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.fixture
def fake_llm_classify(monkeypatch):
    """Injeta um LLM fake determinístico para classify/analyze."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        if getattr(schema, "__name__", "") == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if getattr(schema, "__name__", "") == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[
                    {"id": "AC-001", "description": "X implementado"},
                ],
            )
        if getattr(schema, "__name__", "") == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def test_ac001_task_roda_pipeline_em_vez_de_stub(target_repo):
    """AC-001: task Celery executa PipelineService.run (grafo real, não stub)."""
    from unittest.mock import patch

    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])

    with patch("app.jobs.tasks.PipelineService") as mock_pipe:
        from app.jobs.tasks import start_demand_task

        start_demand_task.run(demand["id"], "some-job-id")
        mock_pipe.assert_called_once()
        args = mock_pipe.return_value.run.call_args.args
        assert args[0] == demand["id"]


def test_ac002_classify_produz_setor_projeto_tipo(fake_llm_classify, target_repo):
    """AC-002: nó classify produz setor/projeto/tipo via LLM estruturado."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])

    resp = client.post(
        f"/demands/{demand['id']}/start",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text

    data = client.get(
        f"/demands/{demand['id']}",
        headers=_auth_header(owner["access_token"]),
    ).json()
    assert "analyzed" in data["status_history"]
    classification = data["classification"]
    assert classification["sector"] == "pagamentos"
    assert classification["type"] == "dev"


def test_ac002_classify_fallback_sem_llm(target_repo):
    """AC-002: sem LLM disponível, usa fallback determinístico (tipo do projeto)."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])

    resp = client.post(
        f"/demands/{demand['id']}/start",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text

    data = client.get(
        f"/demands/{demand['id']}",
        headers=_auth_header(owner["access_token"]),
    ).json()
    assert "analyzed" in data["status_history"]
    assert data["classification"]["type"] == "dev"


def test_ac003_knowledge_carrega_indice_process_spec_e_regras(target_repo):
    """AC-003: nó knowledge carrega índice + review_slugs + regras do tipo."""
    owner = _owner()
    project = _project(owner, target_repo)
    project_id = project["id"]
    hdr = _auth_header(owner["access_token"])

    client.post(f"/projects/{project_id}/scan", headers=hdr)
    client.post("/review-types/seed", headers=hdr)
    client.put(
        f"/projects/{project_id}/config",
        json={"review_slugs": ["security", "tests"]},
        headers=hdr,
    )

    demand = _demand(owner, project_id)
    client.post(f"/demands/{demand['id']}/start", headers=hdr)

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    knowledge = data["knowledge"]
    assert knowledge["index"] is not None
    assert "README.md" in knowledge["index"]["files"]
    assert knowledge["review_slugs"] == ["security", "tests"]
    assert knowledge["rules"]["requires_product_design_review"] is True


def test_ac004_grafo_usa_checkpointer_e_otel_best_effort():
    """AC-004: grafo é construído com checkpointer; tracing best-effort não falha."""
    from app.db.checkpoint import SqlAlchemyCheckpointSaver
    from app.pipeline.graph import build_graph

    graph = build_graph()
    assert isinstance(graph.checkpointer, SqlAlchemyCheckpointSaver)

    # tracing best-effort não falha
    from app.repositories.external.telemetry import get_tracer

    with get_tracer().start_as_current_span("test-span"):
        pass


def test_ac005_demand_status_avanca_ate_knowledge_ready(target_repo):
    """AC-005: Demand.status persiste as transições até o fim do pipeline."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"], kind="docs")

    resp = client.post(
        f"/demands/{demand['id']}/start",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200

    data = client.get(
        f"/demands/{demand['id']}",
        headers=_auth_header(owner["access_token"]),
    ).json()
    # pipeline persiste as transições da S005: queued → classified → knowledge_ready
    assert data["status_history"][:4] == [
        "queued",
        "classified",
        "knowledge_ready",
        "analyzed",
    ]
    assert data["status_history"][-1] == "reviewed"