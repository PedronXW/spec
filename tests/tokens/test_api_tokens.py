"""F-022: API tokens org/projeto/usuário."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import ApiToken
from app.db.session import SessionLocal
from app.main import app
from app.services.token_store import (
    TokenError,
    TokenScopeError,
    ensure_scope,
    verify_token,
)

client = TestClient(app)


def _register(email: str, company: str) -> dict:
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _hdr(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _project(token: str, repo_url: str) -> dict:
    resp = client.post(
        "/projects",
        json={"name": "Core", "repo_url": repo_url, "type": "dev"},
        headers=_hdr(token),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _create_token(owner: dict, **body) -> dict:
    resp = client.post("/tokens", json=body, headers=_hdr(owner["access_token"]))
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_create_and_hash():
    owner = _register("tok@acme.com", "Tokens")
    created = _create_token(
        owner,
        owner_type="user",
        owner_id=owner["user"]["id"],
        name="cli",
        scopes=["events:read"],
    )
    plaintext = created["token"]
    assert plaintext.startswith("dp_user_")
    assert created["prefix"] == plaintext[:12]

    with SessionLocal() as db:
        stored = db.execute(
            select(ApiToken).where(ApiToken.id == created["id"])
        ).scalar_one()
        assert stored.secret_hash != plaintext
        assert plaintext not in stored.secret_hash
        assert stored.prefix == plaintext[:12]
        assert stored.owner_type == "user"
        assert stored.company_id == owner["user"]["organization_id"]


def test_verify_and_revoke():
    owner = _register("rev@acme.com", "Revoke")
    created = _create_token(
        owner,
        owner_type="user",
        owner_id=owner["user"]["id"],
        scopes=["events:read"],
    )
    plaintext = created["token"]

    with SessionLocal() as db:
        token = verify_token(db, plaintext)
        assert token.id == created["id"]
        assert token.last_used_at is not None
        token.expires_at = datetime.now(UTC) - timedelta(minutes=1)
        db.commit()

    with SessionLocal() as db:
        with pytest.raises(TokenError):
            verify_token(db, plaintext)

    other = _create_token(
        owner,
        owner_type="user",
        owner_id=owner["user"]["id"],
        scopes=["events:read"],
    )
    revoked = client.delete(f"/tokens/{other['id']}", headers=_hdr(owner["access_token"]))
    assert revoked.status_code == 200
    with SessionLocal() as db:
        with pytest.raises(TokenError):
            verify_token(db, other["token"])


def test_authorization_and_scope(target_repo):
    owner = _register("auth-tok@acme.com", "Auth Tokens")
    project = _project(owner["access_token"], target_repo)

    org_token = _create_token(
        owner,
        owner_type="org",
        owner_id=owner["user"]["organization_id"],
        scopes=["admin"],
    )
    project_token = _create_token(
        owner,
        owner_type="project",
        owner_id=project["id"],
        scopes=["events:write"],
    )
    assert org_token["token"].startswith("dp_org_")
    assert project_token["token"].startswith("dp_project_")

    member = client.post(
        "/company/members",
        json={"email": "member-tok@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=_hdr(owner["access_token"]),
    )
    assert member.status_code == 200, member.text
    login = client.post(
        "/auth/login",
        json={"email": "member-tok@acme.com", "password": "Str0ngPass!x"},
    )
    assert login.status_code == 200
    denied = client.post(
        "/tokens",
        json={
            "owner_type": "org",
            "owner_id": owner["user"]["organization_id"],
            "scopes": ["admin"],
        },
        headers=_hdr(login.json()["access_token"]),
    )
    assert denied.status_code == 403

    with SessionLocal() as db:
        token = verify_token(db, project_token["token"])
        ensure_scope(token, "events:write")
        with pytest.raises(TokenScopeError):
            ensure_scope(token, "admin")


def test_usage(target_repo):
    owner = _register("use@acme.com", "Usage")
    project = _project(owner["access_token"], target_repo)
    user_token = _create_token(
        owner,
        owner_type="user",
        owner_id=owner["user"]["id"],
        scopes=["events:read"],
    )["token"]
    org_token = _create_token(
        owner,
        owner_type="org",
        owner_id=owner["user"]["organization_id"],
        scopes=["audit:read"],
    )["token"]
    project_token = _create_token(
        owner,
        owner_type="project",
        owner_id=project["id"],
        scopes=["events:write"],
    )["token"]

    me = client.get("/users/me", headers=_hdr(user_token))
    assert me.status_code == 200
    assert me.json()["id"] == owner["user"]["id"]

    who = client.get("/tokens/whoami", headers=_hdr(org_token))
    assert who.status_code == 200
    assert who.json()["owner_type"] == "org"
    who_project = client.get("/tokens/whoami", headers=_hdr(project_token))
    assert who_project.status_code == 200
    assert who_project.json()["owner_type"] == "project"

    listed = client.get("/tokens", headers=_hdr(owner["access_token"]))
    assert listed.status_code == 200
    assert len(listed.json()) >= 3

    org_as_user = client.get("/users/me", headers=_hdr(org_token))
    assert org_as_user.status_code == 401
