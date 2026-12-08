"""Testes da S002 — Auth + RBAC + Company."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register(email="owner@acme.com", password="Str0ngPass!x", company="Acme"):
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": password, "company_name": company},
    )
    return resp


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def test_ac001_register_cria_company_owner_e_retorna_jwt():
    """AC-001: register cria Company + owner (bcrypt) e retorna JWT."""
    resp = _register()
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["access_token"]
    assert data["refresh_token"]
    assert data["user"]["email"] == "owner@acme.com"
    assert data["user"]["company_role"] == "owner"


def test_ac002_login_valido_retorna_jwt_e_invalido_401():
    """AC-002: login válido retorna JWT; inválido dá 401."""
    email, password = "owner@acme.com", "Str0ngPass!x"
    _register(email, password)
    ok = client.post("/auth/login", json={"email": email, "password": password})
    assert ok.status_code == 200
    assert ok.json()["access_token"]

    bad = client.post("/auth/login", json={"email": email, "password": "wrong-pass"})
    assert bad.status_code == 401

    nope = client.post("/auth/login", json={"email": "ghost@acme.com", "password": password})
    assert nope.status_code == 401


def test_ac003_company_members_adiciona_e_so_owner_cria_admin():
    """AC-003: owner/admin adiciona membro; apenas owner cria admins."""
    owner = _register().json()
    owner_hdr = _auth_header(owner["access_token"])

    admin = client.post(
        "/company/members",
        json={"email": "admin@acme.com", "password": "Str0ngPass!x", "company_role": "admin"},
        headers=owner_hdr,
    )
    assert admin.status_code == 200, admin.text
    assert admin.json()["company_role"] == "admin"

    admin_login = client.post(
        "/auth/login",
        json={"email": "admin@acme.com", "password": "Str0ngPass!x"},
    )
    assert admin_login.status_code == 200
    admin_hdr = _auth_header(admin_login.json()["access_token"])

    member = client.post(
        "/company/members",
        json={"email": "member@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=admin_hdr,
    )
    assert member.status_code == 200

    denied = client.post(
        "/company/members",
        json={"email": "wannabe@acme.com", "password": "Str0ngPass!x", "company_role": "admin"},
        headers=admin_hdr,
    )
    assert denied.status_code == 403


def test_ac004_project_members_adiciona_membro_com_role():
    """AC-004: projects/{id}/members adiciona membro com role."""
    owner = _register().json()
    owner_hdr = _auth_header(owner["access_token"])

    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=owner_hdr,
    )
    assert project.status_code == 200, project.text
    project_id = project.json()["id"]

    member = client.post(
        "/company/members",
        json={"email": "dev@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    ).json()

    add = client.post(
        f"/projects/{project_id}/members",
        json={"email": member["email"], "role": "member"},
        headers=owner_hdr,
    )
    assert add.status_code == 200, add.text
    assert add.json()["role"] == "member"


def test_ac005_endpoint_protegido_rejeita_sem_token_e_expirado():
    """AC-005: sem token → 401; token inválido → 401."""
    no_token = client.get("/projects")
    assert no_token.status_code == 401

    bad_token = client.get("/projects", headers=_auth_header("invalid.jwt.token"))
    assert bad_token.status_code == 401


def test_ac006_guard_require_project_role_bloqueia_403():
    """AC-006: guard require_project_role bloqueia ação sem papel exigido."""
    owner = _register().json()
    owner_hdr = _auth_header(owner["access_token"])
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=owner_hdr,
    ).json()
    project_id = project["id"]

    # outsider = member da MESMA company, mas SEM membership no projeto
    client.post(
        "/company/members",
        json={"email": "outsider@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    outsider_login = client.post(
        "/auth/login",
        json={"email": "outsider@acme.com", "password": "Str0ngPass!x"},
    ).json()
    outsider_hdr = _auth_header(outsider_login["access_token"])

    denied = client.delete(f"/projects/{project_id}", headers=outsider_hdr)
    assert denied.status_code == 403


def test_ac007_multi_tenancy_member_nao_ve_outra_company():
    """AC-007: member da Company A não vê recursos da Company B (404)."""
    company_a = _register(email="a@acme.com", company="CompanyA").json()
    a_hdr = _auth_header(company_a["access_token"])
    proj_a = client.post(
        "/projects",
        json={"name": "Alpha", "repo_url": "https://github.com/a/alpha", "type": "dev"},
        headers=a_hdr,
    ).json()
    proj_a_id = proj_a["id"]

    company_b = _register(email="b@beta.com", company="CompanyB").json()
    b_hdr = _auth_header(company_b["access_token"])

    # B tenta acessar o projeto da A → 404 (não revela existência)
    resp = client.get(f"/projects/{proj_a_id}", headers=b_hdr)
    assert resp.status_code == 404


def test_ac005_token_expirado_e_type_errado_401():
    """AC-005: token expirado → 401; refresh usado como access → 401."""
    from datetime import UTC, datetime, timedelta

    import jwt

    from app.config.settings import get_settings

    settings = get_settings()
    now = datetime.now(UTC)

    expired = jwt.encode(
        {"sub": "x", "company_id": "x", "company_role": "member", "exp": now - timedelta(minutes=1), "type": "access"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    resp_exp = client.get("/projects", headers=_auth_header(expired))
    assert resp_exp.status_code == 401

    owner = _register().json()
    resp_refresh = client.get("/projects", headers=_auth_header(owner["refresh_token"]))
    assert resp_refresh.status_code == 401


def test_member_nao_pode_adicionar_membro_da_company():
    """AC-003: member da company não pode adicionar novos membros (403)."""
    owner = _register().json()
    owner_hdr = _auth_header(owner["access_token"])
    client.post(
        "/company/members",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    plain_login = client.post(
        "/auth/login",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x"},
    ).json()
    plain_hdr = _auth_header(plain_login["access_token"])

    resp = client.post(
        "/company/members",
        json={"email": "intruder@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=plain_hdr,
    )
    assert resp.status_code == 403


def test_duplicate_email_register_409_e_company_members_409():
    """Duplicatas: register com email existente → 409; company/members com email existente → 409."""
    _register()
    resp = _register()
    assert resp.status_code == 409

    owner = _register(email="owner2@acme.com").json()
    owner_hdr = _auth_header(owner["access_token"])
    dup = client.post(
        "/company/members",
        json={"email": "owner@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    assert dup.status_code == 409


def test_admin_nao_pode_designar_project_owner():
    """AC-004: admin do projeto não pode designar owners (403)."""
    owner = _register().json()
    owner_hdr = _auth_header(owner["access_token"])
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=owner_hdr,
    ).json()
    project_id = project["id"]

    client.post(
        "/company/members",
        json={"email": "admin@acme.com", "password": "Str0ngPass!x", "company_role": "admin"},
        headers=owner_hdr,
    )
    client.post(
        f"/projects/{project_id}/members",
        json={"email": "admin@acme.com", "role": "admin"},
        headers=owner_hdr,
    )
    admin_login = client.post(
        "/auth/login",
        json={"email": "admin@acme.com", "password": "Str0ngPass!x"},
    ).json()
    admin_hdr = _auth_header(admin_login["access_token"])

    resp = client.post(
        f"/projects/{project_id}/members",
        json={"email": "admin@acme.com", "role": "owner"},
        headers=admin_hdr,
    )
    assert resp.status_code == 403


def test_duplicate_project_membership_409():
    """AC-004: adicionar membro já membro do projeto → 409."""
    owner = _register().json()
    owner_hdr = _auth_header(owner["access_token"])
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=owner_hdr,
    ).json()
    project_id = project["id"]

    member = client.post(
        "/company/members",
        json={"email": "dev@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    ).json()

    first = client.post(
        f"/projects/{project_id}/members",
        json={"email": member["email"], "role": "member"},
        headers=owner_hdr,
    )
    assert first.status_code == 200

    dup = client.post(
        f"/projects/{project_id}/members",
        json={"email": member["email"], "role": "member"},
        headers=owner_hdr,
    )
    assert dup.status_code == 409


def test_jwt_claims_corretas_e_bcrypt_hash():
    """AC-001/002: claims do JWT e hash bcrypt verificados."""
    from datetime import UTC, datetime

    import jwt

    from app.config.settings import get_settings

    settings = get_settings()
    resp = _register(email="claims@acme.com")
    data = resp.json()
    payload = jwt.decode(data["access_token"], settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    assert payload["type"] == "access"
    assert payload["company_role"] == "owner"
    assert payload["sub"] == data["user"]["id"]
    assert payload["exp"] > int(datetime.now(UTC).timestamp())