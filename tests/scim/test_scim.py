"""F-047: SCIM Users."""

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.models import OrganizationMembership, User, WorkspaceMembership
from app.db.session import SessionLocal
from app.main import app

client = TestClient(app)


def _register(email="idp@acme.com", company="IdP") -> dict:
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _hdr(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _org_token(owner: dict, scopes=None) -> str:
    resp = client.post(
        "/tokens",
        json={
            "owner_type": "org",
            "owner_id": owner["user"]["organization_id"],
            "scopes": scopes or ["scim:users"],
        },
        headers=_hdr(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["token"]


def _payload(email="new@acme.com", active=True) -> dict:
    return {
        "schemas": ["urn:ietf:params:scim:schemas:core:2.0:User"],
        "userName": email,
        "emails": [{"value": email, "primary": True}],
        "active": active,
    }


def test_create_and_list():
    owner = _register()
    token = _org_token(owner)
    resp = client.post("/scim/v2/Users", json=_payload(), headers=_hdr(token))
    assert resp.status_code in (200, 201), resp.text
    body = resp.json()
    assert body["userName"] == "new@acme.com"
    user_id = body["id"]

    with SessionLocal() as db:
        user = db.get(User, user_id)
        assert user is not None and user.email == "new@acme.com"
        org_membership = db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == user_id,
                OrganizationMembership.organization_id
                == owner["user"]["organization_id"],
            )
        )
        assert org_membership is not None
        ws_membership = db.scalar(
            select(WorkspaceMembership).where(WorkspaceMembership.user_id == user_id)
        )
        assert ws_membership is not None

    listed = client.get("/scim/v2/Users", headers=_hdr(token))
    assert listed.status_code == 200
    assert any(item["id"] == user_id for item in listed.json()["Resources"])


def test_deactivate_and_denied_tokens():
    owner = _register("idp2@acme.com", "IdP2")
    token = _org_token(owner)
    created = client.post("/scim/v2/Users", json=_payload("drop@acme.com"), headers=_hdr(token)).json()
    deleted = client.delete(f"/scim/v2/Users/{created['id']}", headers=_hdr(token))
    assert deleted.status_code == 200
    with SessionLocal() as db:
        assert db.scalar(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == created["id"]
            )
        ) is None

    user_token = client.post(
        "/tokens",
        json={"owner_type": "user", "owner_id": owner["user"]["id"], "scopes": ["scim:users"]},
        headers=_hdr(owner["access_token"]),
    ).json()["token"]
    denied = client.get("/scim/v2/Users", headers=_hdr(user_token))
    assert denied.status_code in (401, 403)


def test_invalid_payload():
    owner = _register("idp3@acme.com", "IdP3")
    token = _org_token(owner)
    resp = client.post("/scim/v2/Users", json={"active": True}, headers=_hdr(token))
    assert resp.status_code == 400
