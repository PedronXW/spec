"""Testes da S008 — Verifier (testes por AC)."""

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
    """Injeta LLM fake para classify/analyze/implement/test_author."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[
                    {"id": "AC-001", "description": "X implementado"},
                    {"id": "AC-002", "description": "testes verdes"},
                ],
            )
        if name == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        if name == "Tests":
            return schema(
                files=[
                    {"path": "tests/test_ac001.py", "content": "def test_x():\n    assert True\n", "ac_id": "AC-001"},
                    {"path": "tests/test_ac002.py", "content": "def test_y():\n    assert True\n", "ac_id": "AC-002"},
                ]
            )
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def test_ac001_test_author_gera_testes_por_ac(fake_llm, target_repo):
    """AC-001: nó test_author gera testes por AC, persistidos em tests."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert "verified" in data["status_history"]
    assert len(data["tests"]["files"]) == 2
    assert data["tests"]["files"][0]["ac_id"]


def test_ac002_verify_valida_ac_teste_e_passa(fake_llm, target_repo):
    """AC-002: verify valida AC↔teste e marca ok (compile válido)."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["test_results"]
    for result in data["test_results"]:
        assert result["status"] in {"ok", "fail"}
    assert all(r["status"] == "ok" for r in data["test_results"])
    assert len(data["test_results"]) == 2


def test_ac003_ac_sem_teste_nao_avanca_para_verified(monkeypatch, target_repo):
    """AC-003: AC sem teste → demanda fica em verified_failed (não verified)."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[
                    {"id": "AC-001", "description": "X"},
                    {"id": "AC-002", "description": "Y"},
                ],
            )
        if name == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        if name == "Tests":
            # gera teste apenas para AC-001 (AC-002 sem teste)
            return schema(files=[{"path": "tests/test_ac001.py", "content": "def test_x():\n    assert True\n", "ac_id": "AC-001"}])
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)

    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "blocked"
    assert "sem teste associado" in data["blocked_reason"]


def test_ac004_verified_com_test_results_e_history(fake_llm, target_repo):
    """AC-004: demanda avança para verified com test_results; status_history."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert "verified" in data["status_history"]
    assert data["status_history"][:7] == [
        "queued",
        "classified",
        "knowledge_ready",
        "analyzed",
        "tests_authored",
        "implemented",
        "verified",
    ]


def test_fallback_sem_llm(target_repo):
    """Fallback: sem LLM, testes são marcados e bloqueiam demanda de código."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "blocked"
    assert "fallback" in data["blocked_reason"]
    assert data["tests"]["fallback"] is True
    assert data["tests"]["files"]