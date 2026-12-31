"""Testes da S006 — Análise e critérios de aceite."""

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


def _demand(owner, project_id, title="Implementar X"):
    resp = client.post(
        "/demands",
        json={"title": title, "description": "desc", "project_id": project_id},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.fixture
def fake_llm(monkeypatch):
    """Injeta LLM fake que devolve um resultado deterministicamente."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        if getattr(schema, "__name__", "") == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if getattr(schema, "__name__", "") == "Analysis":
            return schema(
                plan="Implementar endpoint X com TDD.",
                acceptance_criteria=[
                    {"id": "AC-001", "description": "endpoint X existe"},
                    {"id": "AC-002", "description": "testes verdes"},
                ],
            )
        if getattr(schema, "__name__", "") == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def test_ac001_analyze_gera_plano_e_acs(fake_llm, target_repo):
    """AC-001: nó analyze gera plano + acceptance_criteria via LLM."""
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
    assert data["plan"]
    assert len(data["acceptance_criteria"]) == 2


def test_ac002_acs_persistidos_com_id_unico(fake_llm, target_repo):
    """AC-002: ACs persistidos na demanda com id único + description."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    ids = [ac["id"] for ac in data["acceptance_criteria"]]
    assert len(ids) == len(set(ids))  # únicos
    for ac in data["acceptance_criteria"]:
        assert ac["id"]
        assert ac["description"]


def test_ac003_demanda_avanca_para_analyzed(fake_llm, target_repo):
    """AC-003: demanda avança para analyzed; status_history registra."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["status_history"][:4] == [
        "queued",
        "classified",
        "knowledge_ready",
        "analyzed",
    ]


def test_ac004_get_demands_expoe_plan_e_acs(fake_llm, target_repo):
    """AC-004: GET /demands/{id} expõe plan e acceptance_criteria (nome ASCII)."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert "plan" in data
    assert "acceptance_criteria" in data
    assert isinstance(data["acceptance_criteria"], list)


def test_analyze_fallback_sem_llm(target_repo):
    """Fallback: sem LLM, gera AC genérico a partir do título."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"], title="Suportar webhook")
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert "analyzed" in data["status_history"]
    assert data["acceptance_criteria"]
    assert "webhook" in data["acceptance_criteria"][0]["description"].lower()