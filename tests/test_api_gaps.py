"""Testes da F1 — Gaps de API para o frontend (CORS, /users/me, membros)."""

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


def _member_headers(owner):
    owner_hdr = _auth_header(owner["access_token"])
    client.post(
        "/company/members",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    login = client.post(
        "/auth/login",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x"},
    )
    return _auth_header(login.json()["access_token"])


def test_ac001_cors_habilitado():
    """AC-001: CORS habilitado com origens configuráveis; preflight OK."""
    resp = client.options(
        "/projects",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    # origem não permitida (default é localhost:3000/5173) → sem header de origem
    resp2 = client.options(
        "/projects",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert resp2.headers.get("access-control-allow-origin") is None


def test_cors_rejeita_localhost_fora_de_dev():
    """Segurança: fora de dev, CORS_ORIGINS não pode conter localhost."""
    import pytest

    from app.config.settings import Settings

    with pytest.raises(ValueError):
        Settings(env="prod", jwt_secret="x-secret", cors_origins="http://localhost:3000")

    ok = Settings(
        env="prod",
        jwt_secret="x-secret",
        cors_origins="https://app.acme.com,https://admin.acme.com",
    )
    assert "app.acme.com" in ok.cors_origins


def test_ac002_users_me_retorna_perfil():
    """AC-002: GET /users/me retorna perfil; sem token → 401."""
    owner = _owner()
    resp = client.get("/users/me", headers=_auth_header(owner["access_token"]))
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["id"] == owner["user"]["id"]
    assert data["email"] == "owner@acme.com"
    assert data["company_id"] == owner["user"]["company_id"]
    assert data["company_role"] == "owner"

    assert client.get("/users/me").status_code == 401
    assert client.get("/users/me", headers={"Authorization": "Bearer invalid"}).status_code == 401


def test_ac003_company_members_lista_owner_admin():
    """AC-003: GET /company/members (owner/admin) lista; member → 403."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    client.post(
        "/company/members",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    client.post(
        "/company/members",
        json={"email": "admin@acme.com", "password": "Str0ngPass!x", "company_role": "admin"},
        headers=owner_hdr,
    )

    resp = client.get("/company/members", headers=owner_hdr)
    assert resp.status_code == 200, resp.text
    emails = {m["email"] for m in resp.json()}
    assert emails == {"owner@acme.com", "plain@acme.com", "admin@acme.com"}
    roles = {m["email"]: m["company_role"] for m in resp.json()}
    assert roles["owner@acme.com"] == "owner"
    assert roles["admin@acme.com"] == "admin"

    member_hdr = _member_headers(owner)
    assert client.get("/company/members", headers=member_hdr).status_code == 403


def test_ac004_project_members_lista_com_role():
    """AC-004: GET /projects/{id}/members lista com role; 403/404."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "/tmp/x", "type": "dev"},
        headers=owner_hdr,
    ).json()
    pid = project["id"]

    # owner já é membro do projeto (owner)
    resp = client.get(f"/projects/{pid}/members", headers=owner_hdr)
    assert resp.status_code == 200, resp.text
    assert len(resp.json()) == 1
    assert resp.json()[0]["email"] == "owner@acme.com"
    assert resp.json()[0]["role"] == "owner"

    # member sem membership → 403
    member_hdr = _member_headers(owner)
    assert client.get(f"/projects/{pid}/members", headers=member_hdr).status_code == 403

    # outra company → 404
    other = _register(email="o@beta.com", company="Beta").json()
    other_hdr = _auth_header(other["access_token"])
    assert client.get(f"/projects/{pid}/members", headers=other_hdr).status_code == 404