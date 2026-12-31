"""Testes da S013 — Review workflow + UI + merge configurável."""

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


def _project(owner, repo_url, name="Core", merge_policy="manual"):
    resp = client.post(
        "/projects",
        json={"name": name, "repo_url": repo_url, "type": "dev"},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    project = resp.json()
    if merge_policy != "manual":
        client.put(
            f"/projects/{project['id']}/config",
            json={"merge_policy": merge_policy},
            headers=_auth_header(owner["access_token"]),
        )
    return project


def _demand(owner, project_id):
    resp = client.post(
        "/demands",
        json={"title": "Implementar X", "description": "desc", "project_id": project_id},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.fixture
def fake_llm(monkeypatch):
    """LLM fake: pipeline até reviewed (approved)."""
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
                findings=[{"severity": "low", "file": "src/x.py", "issue": "x", "suggestion": "y"}],
            )
        raise AssertionError(f"schema inesperado: {schema}")

    monkeypatch.setattr(LLMService, "structured_output", _structured)


def _run_to_reviewed(owner, project_id, demand_id):
    """Roda o pipeline até reviewed."""
    hdr = _auth_header(owner["access_token"])
    client.post(f"/demands/{demand_id}/start", headers=hdr)


def test_ac001_review_start_in_review(fake_llm, target_repo):
    """AC-001: review/start → in_review; auto-inicia preview."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])
    _run_to_reviewed(owner, project["id"], demand["id"])

    resp = client.post(f"/demands/{demand['id']}/review/start", headers=hdr)
    assert resp.status_code == 200, resp.text
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "in_review"
    assert data["preview"]["status"] == "running"


def test_ac002_review_approve_manual(fake_llm, target_repo):
    """AC-002: approve com merge_policy manual → approved, sem merge."""
    owner = _owner()
    project = _project(owner, target_repo, merge_policy="manual")
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])
    _run_to_reviewed(owner, project["id"], demand["id"])
    client.post(f"/demands/{demand['id']}/review/start", headers=hdr)

    resp = client.post(f"/demands/{demand['id']}/review/approve", headers=hdr)
    assert resp.status_code == 200, resp.text
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "approved"
    assert data["review"]["merge_result"] == "manual"


def test_ac002_review_approve_auto(fake_llm, target_repo):
    """AC-002: approve com merge_policy auto → approved + merge sinalizado."""
    owner = _owner()
    project = _project(owner, target_repo, merge_policy="auto")
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])
    _run_to_reviewed(owner, project["id"], demand["id"])
    client.post(f"/demands/{demand['id']}/review/start", headers=hdr)

    resp = client.post(f"/demands/{demand['id']}/review/approve", headers=hdr)
    assert resp.status_code == 200, resp.text
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "approved"
    assert data["review"]["merge_result"] == "auto"


def test_ac003_review_reject(fake_llm, target_repo):
    """AC-003: review/reject com feedback → rejected."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])
    _run_to_reviewed(owner, project["id"], demand["id"])
    client.post(f"/demands/{demand['id']}/review/start", headers=hdr)

    resp = client.post(
        f"/demands/{demand['id']}/review/reject",
        json={"feedback": "precisa ajustar"},
        headers=hdr,
    )
    assert resp.status_code == 200, resp.text
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["status"] == "rejected"
    assert data["review"]["feedback"] == "precisa ajustar"


def test_ac004_merge_policy_auto_lida_do_config(fake_llm, target_repo):
    """AC-004: merge_policy do ProjectConfig decide merge."""
    from app.db.session import SessionLocal
    from app.repositories.project import ProjectRepository

    owner = _owner()
    project = _project(owner, target_repo, merge_policy="auto")
    with SessionLocal() as db:
        config = ProjectRepository(db).get_config(project["id"])
        assert config.merge_policy == "auto"


def test_ac005_get_demands_expoe_review(fake_llm, target_repo):
    """AC-005: GET /demands/{id} expõe review (status, verdict, merge_result)."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _demand(owner, project["id"])
    hdr = _auth_header(owner["access_token"])
    _run_to_reviewed(owner, project["id"], demand["id"])
    client.post(f"/demands/{demand['id']}/review/start", headers=hdr)
    client.post(f"/demands/{demand['id']}/review/approve", headers=hdr)

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert "review" in data
    assert data["review"]["status"] == "approved"
    assert data["review"]["verdict"] == "approved"
    assert data["review"]["merge_result"]