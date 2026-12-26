"""F-020: wiring de Organization/Workspace na API e RBAC."""

import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import (
    Company,
    EventRecord,
    Organization,
    OrganizationMembership,
    Project,
    User,
    Workspace,
    WorkspaceMembership,
)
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


def _hdr(token: str, **extra) -> dict:
    return {"Authorization": f"Bearer {token}", **extra}


def _project(token: str, repo_url: str) -> dict:
    resp = client.post(
        "/projects",
        json={"name": "Core", "repo_url": repo_url, "type": "dev"},
        headers=_hdr(token),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_register_bootstrap():
    body = _register("owner@acme.com", "Acme Corp")
    user = body["user"]
    assert user["organization_id"]
    assert user["workspace_id"]
    assert user["company_id"] == user["organization_id"]

    with SessionLocal() as db:
        stored = db.execute(
            select(User).where(User.email == "owner@acme.com")
        ).scalar_one()
        organization = db.get(Organization, user["organization_id"])
        workspace = db.get(Workspace, user["workspace_id"])
        company = db.get(Company, user["organization_id"])
        org_membership = db.execute(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization.id,
                OrganizationMembership.user_id == stored.id,
            )
        ).scalar_one()
        ws_membership = db.execute(
            select(WorkspaceMembership).where(
                WorkspaceMembership.workspace_id == workspace.id,
                WorkspaceMembership.user_id == stored.id,
            )
        ).scalar_one()

        assert organization.slug
        assert workspace.organization_id == organization.id
        assert workspace.slug == "default"
        assert company is not None and company.id == organization.id
        assert stored.company_id == organization.id
        assert org_membership.role == "owner"
        assert ws_membership.role == "admin"


def test_users_me_context_and_headers():
    body = _register("ctx@acme.com", "Ctx")
    token = body["access_token"]
    organization_id = body["user"]["organization_id"]
    workspace_id = body["user"]["workspace_id"]

    me = client.get("/users/me", headers=_hdr(token))
    assert me.status_code == 200
    assert me.json()["organization_id"] == organization_id
    assert me.json()["workspace_id"] == workspace_id

    ok = client.get(
        "/users/me",
        headers=_hdr(token, **{"X-Org-Id": organization_id, "X-Workspace-Id": workspace_id}),
    )
    assert ok.status_code == 200

    foreign_org = client.get(
        "/users/me", headers=_hdr(token, **{"X-Org-Id": str(uuid.uuid4())})
    )
    assert foreign_org.status_code == 403
    foreign_ws = client.get(
        "/users/me", headers=_hdr(token, **{"X-Workspace-Id": str(uuid.uuid4())})
    )
    assert foreign_ws.status_code == 403

    with SessionLocal() as db:
        db.query(WorkspaceMembership).filter(
            WorkspaceMembership.user_id == body["user"]["id"],
            WorkspaceMembership.workspace_id == workspace_id,
        ).delete()
        db.commit()
    revoked_ws = client.get(
        "/users/me", headers=_hdr(token, **{"X-Workspace-Id": workspace_id})
    )
    assert revoked_ws.status_code == 403


def test_project_scoped_to_org(target_repo):
    first = _register("p1@acme.com", "First")
    second = _register("p2@acme.com", "Second")

    project = _project(first["access_token"], target_repo)

    with SessionLocal() as db:
        stored = db.get(Project, project["id"])
        assert stored.organization_id == first["user"]["organization_id"]
        assert stored.workspace_id == first["user"]["workspace_id"]
        assert stored.company_id == first["user"]["organization_id"]

    denied = client.get(f"/projects/{project['id']}", headers=_hdr(second["access_token"]))
    assert denied.status_code == 404
    listed = client.get("/projects", headers=_hdr(second["access_token"]))
    assert listed.status_code == 200
    assert all(item["id"] != project["id"] for item in listed.json())

    with SessionLocal() as db:
        db.add(
            OrganizationMembership(
                organization_id=second["user"]["organization_id"],
                user_id=first["user"]["id"],
                role="member",
            )
        )
        db.add(
            WorkspaceMembership(
                workspace_id=second["user"]["workspace_id"],
                user_id=first["user"]["id"],
                role="member",
            )
        )
        db.commit()
    escalation = client.post(
        "/projects",
        json={"name": "Escalated", "repo_url": target_repo, "type": "dev"},
        headers=_hdr(
            first["access_token"],
            **{
                "X-Org-Id": second["user"]["organization_id"],
                "X-Workspace-Id": second["user"]["workspace_id"],
            },
        ),
    )
    assert escalation.status_code == 403


def test_events_use_org_scope(target_repo):
    owner = _register("ev@acme.com", "Events Org")
    project = _project(owner["access_token"], target_repo)

    created = client.post(
        "/events",
        json={
            "project_id": project["id"],
            "type": "run.started",
            "actor": "oracle",
            "run_id": "r1",
        },
        headers=_hdr(owner["access_token"]),
    )
    assert created.status_code == 200, created.text

    with SessionLocal() as db:
        event = db.execute(
            select(EventRecord).where(EventRecord.id == created.json()["id"])
        ).scalar_one()
        assert event.company_id == owner["user"]["organization_id"]
        assert event.project_id == project["id"]
