"""Testes da S011 — Review battery (LLM)."""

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


def _seed_review_types(owner):
    hdr = _auth_header(owner["access_token"])
    client.post("/review-types/seed", headers=hdr)


@pytest.fixture
def fake_llm_ok(monkeypatch):
    """LLM fake: revisões sem findings bloqueantes → approved."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[{"id": "AC-001", "description": "X"}],
            )
        if name == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        if name == "Tests":
            return schema(files=[{"path": "tests/test_ac001.py", "content": "def test_x():\n    assert True\n", "ac_id": "AC-001"}])
        if name == "ReviewResult":
            return schema(
                slug="security",
                verdict="approved",
                findings=[{"severity": "low", "file": "src/x.py", "issue": "cosmético", "suggestion": "melhorar"}],
            )
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


@pytest.fixture
def fake_llm_changes(monkeypatch):
    """LLM fake: revisão com finding crítico → changes_required."""
    from app.repositories.external.llm_client import LLMService

    def _structured(self, schema, prompt, **kwargs):
        name = getattr(schema, "__name__", "")
        if name == "Classification":
            return schema(sector="pagamentos", project="Core", type="dev")
        if name == "Analysis":
            return schema(
                plan="Implementar X.",
                acceptance_criteria=[{"id": "AC-001", "description": "X"}],
            )
        if name == "Implementation":
            return schema(files=[{"path": "src/x.py", "content": "def x():\n    return 1\n"}])
        if name == "Tests":
            return schema(files=[{"path": "tests/test_ac001.py", "content": "def test_x():\n    assert True\n", "ac_id": "AC-001"}])
        if name == "ReviewResult":
            return schema(
                slug="security",
                verdict="changes_required",
                findings=[{"severity": "critical", "file": "src/x.py", "issue": "vuln", "suggestion": "corrigir"}],
            )
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def test_ac001_review_battery_persiste_review_results(fake_llm_ok, target_repo):
    """AC-001: review_battery executa ReviewTypes via LLM e persiste review_results."""
    owner = _owner()
    _seed_review_types(owner)
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/start", headers=hdr)
    assert resp.status_code == 200, resp.text

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["review_results"]
    # pelo menos uma revisão por tipo (security) com findings
    assert any(r["slug"] == "security" for r in data["review_results"])


def test_ac002_consolida_veredito_approved(fake_llm_ok, target_repo):
    """AC-002: sem finding bloqueante → veredito approved."""
    owner = _owner()
    _seed_review_types(owner)
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["review_verdict"] == "approved"
    assert all(r["verdict"] == "approved" for r in data["review_results"])


def test_ac003_reviewed_com_history(fake_llm_ok, target_repo):
    """AC-003: demanda avança para reviewed (approved); history."""
    owner = _owner()
    _seed_review_types(owner)
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["status"] == "reviewed"
    assert data["status_history"][-1] == "reviewed"


def test_ac003_review_failed_quando_changes_required(fake_llm_changes, target_repo):
    """AC-003: finding bloqueante → review_failed."""
    owner = _owner()
    _seed_review_types(owner)
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert data["status"] == "review_failed"
    assert data["review_verdict"] == "changes_required"


def test_ac004_get_demands_expoe_review_results(fake_llm_ok, target_repo):
    """AC-004: GET /demands/{id} expõe review_results e review_verdict."""
    owner = _owner()
    _seed_review_types(owner)
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()

    assert "review_results" in data
    assert "review_verdict" in data
    assert isinstance(data["review_results"], list)