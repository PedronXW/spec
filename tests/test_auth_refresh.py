"""AC-004: POST /auth/refresh renova tokens e rejeita casos inválidos."""

import time

import jwt
from fastapi.testclient import TestClient

from app.config.settings import get_settings
from app.main import app

client = TestClient(app)


def _register(email="refresh@acme.com"):
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": "Acme"},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_refresh_rotates_tokens():
    data = _register()
    resp = client.post("/auth/refresh", json={"refresh_token": data["refresh_token"]})
    assert resp.status_code == 200, resp.text
    new = resp.json()
    assert new["access_token"]
    assert new["refresh_token"]
    assert new["access_token"] != data["access_token"]
    assert new["refresh_token"] != data["refresh_token"]
    assert client.get("/users/me", headers=_auth(new["access_token"])).status_code == 200
    again = client.post("/auth/refresh", json={"refresh_token": new["refresh_token"]})
    assert again.status_code == 200


def test_refresh_rejects_access_token():
    data = _register()
    resp = client.post("/auth/refresh", json={"refresh_token": data["access_token"]})
    assert resp.status_code == 401


def test_refresh_rejects_invalid_token():
    assert client.post("/auth/refresh", json={"refresh_token": "nope"}).status_code == 401


def test_refresh_rejects_expired_token():
    data = _register()
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": data["user"]["id"],
            "company_id": data["user"]["company_id"],
            "company_role": "owner",
            "type": "refresh",
            "exp": int(time.time()) - 60,
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    assert client.post("/auth/refresh", json={"refresh_token": expired}).status_code == 401


def test_refresh_rejects_unknown_user():
    data = _register()
    settings = get_settings()
    token = jwt.encode(
        {
            "sub": "missing-user",
            "company_id": data["user"]["company_id"],
            "company_role": "owner",
            "type": "refresh",
            "exp": int(time.time()) + 60,
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    assert client.post("/auth/refresh", json={"refresh_token": token}).status_code == 401
