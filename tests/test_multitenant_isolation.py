"""F-067: isolamento multitenant por empresa (Organization)."""

from fastapi.testclient import TestClient

from app.db.models import Project
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)


def _register(email: str, company: str) -> dict:
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _project(token: str, repo_url: str) -> dict:
    resp = client.post(
        "/projects",
        json={"name": "Core", "repo_url": repo_url, "type": "dev"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _hdr(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_projects_are_isolated_between_companies(target_repo):
    a = _register("a@acme.com", "Company A")
    b = _register("b@acme.com", "Company B")
    assert a["user"]["organization_id"] != b["user"]["organization_id"]

    project = _project(a["access_token"], target_repo)

    with SessionLocal() as db:
        stored = db.get(Project, project["id"])
        assert stored is not None
        assert stored.company_id == a["user"]["organization_id"]
        assert not hasattr(stored, "organization_id")

    denied = client.get(f"/projects/{project['id']}", headers=_hdr(b["access_token"]))
    assert denied.status_code == 404

    listed_b = client.get("/projects", headers=_hdr(b["access_token"]))
    assert listed_b.status_code == 200
    assert all(item["id"] != project["id"] for item in listed_b.json())


def test_demands_and_events_are_isolated(target_repo):
    a = _register("dem-a@acme.com", "Demand A")
    b = _register("dem-b@acme.com", "Demand B")
    project = _project(a["access_token"], target_repo)

    demand = client.post(
        "/demands",
        json={"project_id": project["id"], "title": "T", "description": "D"},
        headers=_hdr(a["access_token"]),
    )
    assert demand.status_code == 200, demand.text

    foreign_demand = client.get(
        f"/demands/{demand.json()['id']}", headers=_hdr(b["access_token"])
    )
    assert foreign_demand.status_code == 404

    foreign_list = client.get(
        "/demands",
        params={"project_id": project["id"]},
        headers=_hdr(b["access_token"]),
    )
    assert foreign_list.status_code == 404

    foreign_event = client.post(
        "/events",
        json={"project_id": project["id"], "type": "run.started", "actor": "oracle"},
        headers=_hdr(b["access_token"]),
    )
    assert foreign_event.status_code == 404

    foreign_events = client.get(
        f"/projects/{project['id']}/events", headers=_hdr(b["access_token"])
    )
    assert foreign_events.status_code == 404


def test_review_types_are_isolated_between_companies(target_repo):
    a = _register("rev-a@acme.com", "Review A")
    b = _register("rev-b@acme.com", "Review B")

    created = client.post(
        "/review-types",
        json={
            "slug": "custom-a",
            "name": "Custom A",
            "description": "d",
            "prompt": "p",
        },
        headers=_hdr(a["access_token"]),
    )
    assert created.status_code == 200, created.text

    listed_b = client.get("/review-types", headers=_hdr(b["access_token"]))
    assert listed_b.status_code == 200
    assert all(item["slug"] != "custom-a" for item in listed_b.json())
