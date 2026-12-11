"""Testes da F-003 — Reestruturação do frontend + dashboard de projeto.

Cobrem os ACs de backend da Spec 1:
- AC-002: GET /projects filtra por acesso do usuário.
- AC-007: POST /auth/change-password troca a senha com a atual correta.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _register(email="owner@acme.com", password="Str0ngPass!x", company="Acme"):
    return client.post(
        "/auth/register",
        json={"email": email, "password": password, "company_name": company},
    ).json()


def _login(email, password="Str0ngPass!x"):
    return client.post(
        "/auth/login", json={"email": email, "password": password}
    ).json()


def _create_project(hdr, name="Core", repo_url="https://github.com/acme/core"):
    resp = client.post(
        "/projects", json={"name": name, "repo_url": repo_url, "type": "dev"}, headers=hdr
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _add_company_member(hdr, email):
    resp = client.post(
        "/company/members",
        json={"email": email, "password": "Str0ngPass!x", "company_role": "member"},
        headers=hdr,
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _add_project_member(hdr, project_id, email, role="member"):
    resp = client.post(
        f"/projects/{project_id}/members",
        json={"email": email, "role": role},
        headers=hdr,
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


# ---------------------------------------------------------------- AC-002


def test_ac002_owner_admin_ve_todos_os_projetos():
    """AC-002: owner/admin da empresa vê todos os projetos da company."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _create_project(owner_hdr, name="Alpha", repo_url="https://github.com/acme/alpha")
    _create_project(owner_hdr, name="Beta", repo_url="https://github.com/acme/beta")

    listing = client.get("/projects", headers=owner_hdr)
    assert listing.status_code == 200
    names = {p["name"] for p in listing.json()}
    assert names == {"Alpha", "Beta"}


def test_ac002_member_ve_apenas_projetos_onde_eh_membro():
    """AC-002: member vê só os projetos onde tem membership."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    alpha = _create_project(owner_hdr, name="Alpha", repo_url="https://github.com/acme/alpha")
    beta = _create_project(owner_hdr, name="Beta", repo_url="https://github.com/acme/beta")

    _add_company_member(owner_hdr, "dev@acme.com")
    member = _login("dev@acme.com")
    member_hdr = _auth_header(member["access_token"])

    # antes de ser membro de qualquer projeto → lista vazia
    listing = client.get("/projects", headers=member_hdr)
    assert listing.status_code == 200
    assert listing.json() == []

    # vira membro só do Alpha
    _add_project_member(owner_hdr, alpha["id"], "dev@acme.com", "member")
    listing = client.get("/projects", headers=member_hdr)
    names = {p["name"] for p in listing.json()}
    assert names == {"Alpha"}
    assert all(p["id"] != beta["id"] for p in listing.json())


# ---------------------------------------------------------------- AC-007


def test_ac007_change_password_com_atual_correta_200_e_login_novo():
    """AC-007: troca a senha com a atual correta e a nova válida."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])

    resp = client.post(
        "/auth/change-password",
        json={"current_password": "Str0ngPass!x", "new_password": "NovaSenha!234"},
        headers=hdr,
    )
    assert resp.status_code == 200, resp.text

    # senha antiga não funciona mais
    old = client.post("/auth/login", json={"email": "owner@acme.com", "password": "Str0ngPass!x"})
    assert old.status_code == 401

    # senha nova funciona
    new_login = _login("owner@acme.com", "NovaSenha!234")
    assert new_login["access_token"]


def test_ac007_change_password_sem_token_401():
    """AC-007: sem token → 401."""
    resp = client.post(
        "/auth/change-password",
        json={"current_password": "Str0ngPass!x", "new_password": "NovaSenha!234"},
    )
    assert resp.status_code == 401


def test_ac007_change_password_atual_incorreta_erro():
    """AC-007: senha atual incorreta → erro (400)."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])

    resp = client.post(
        "/auth/change-password",
        json={"current_password": "senha-errada", "new_password": "NovaSenha!234"},
        headers=hdr,
    )
    assert resp.status_code == 400
