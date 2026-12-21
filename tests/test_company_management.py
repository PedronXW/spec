"""Testes da F-006 — Gestão da empresa (endpoints company).

Cobrem os ACs de backend:
- AC-001: GET /company retorna id, name e members_count (qualquer membro autenticado).
- AC-002: PUT /company atualiza o name (owner/admin); member → 403; nome vazio → 422.
- AC-003: PUT /company/members/{user_id}/role com regras de cargo.
- AC-004: DELETE /company/members/{user_id} com regras + remoção das memberships.
"""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register(email="owner@acme.com", password="Str0ngPass!x", company="Acme"):
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": password, "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _add_member(owner_hdr, email, role="member"):
    resp = client.post(
        "/company/members",
        json={"email": email, "password": "Str0ngPass!x", "company_role": role},
        headers=owner_hdr,
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _login(email, password="Str0ngPass!x"):
    resp = client.post("/auth/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()


# ---------------------------------------------------------------- AC-001


def test_ac001_get_company_owner_retorna_info():
    """AC-001: owner vê id, name e members_count."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])

    resp = client.get("/company", headers=hdr)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["name"] == "Acme"
    assert data["id"]
    assert data["members_count"] == 1


def test_ac001_get_company_member_tambem_acessa():
    """AC-001: member autenticado também vê a info da empresa."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _add_member(owner_hdr, "plain@acme.com")
    member = _login("plain@acme.com")
    member_hdr = _auth_header(member["access_token"])

    resp = client.get("/company", headers=member_hdr)
    assert resp.status_code == 200, resp.text
    assert resp.json()["name"] == "Acme"
    assert resp.json()["members_count"] == 2


def test_ac001_get_company_sem_token_401():
    """AC-001: sem token → 401."""
    assert client.get("/company").status_code == 401


# ---------------------------------------------------------------- AC-002


def test_ac002_put_company_owner_atualiza_nome():
    """AC-002: owner atualiza o nome da empresa."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])

    resp = client.put("/company", json={"name": "Acme V2"}, headers=hdr)
    assert resp.status_code == 200, resp.text
    assert resp.json()["name"] == "Acme V2"

    # GET reflete
    assert client.get("/company", headers=hdr).json()["name"] == "Acme V2"


def test_ac002_put_company_member_403():
    """AC-002: member → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _add_member(owner_hdr, "plain@acme.com")
    member = _login("plain@acme.com")
    member_hdr = _auth_header(member["access_token"])

    resp = client.put("/company", json={"name": "Hack"}, headers=member_hdr)
    assert resp.status_code == 403


def test_ac002_put_company_nome_vazio_422():
    """AC-002: nome vazio → 422."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])

    resp = client.put("/company", json={"name": "  "}, headers=hdr)
    assert resp.status_code == 422


# ---------------------------------------------------------------- AC-003


def test_ac003_put_member_role_owner_promove():
    """AC-003: owner promove member → admin."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    member = _add_member(owner_hdr, "plain@acme.com")

    resp = client.put(
        f"/company/members/{member['id']}/role",
        json={"company_role": "admin"},
        headers=owner_hdr,
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["company_role"] == "admin"


def test_ac003_put_member_role_admin_nao_promove_owner():
    """AC-003: admin não pode designar owner → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _add_member(owner_hdr, "admin@acme.com", role="admin")
    member = _add_member(owner_hdr, "plain@acme.com")
    admin_hdr = _auth_header(_login("admin@acme.com")["access_token"])

    resp = client.put(
        f"/company/members/{member['id']}/role",
        json={"company_role": "owner"},
        headers=admin_hdr,
    )
    assert resp.status_code == 403


def test_ac003_put_member_role_member_403():
    """AC-003: member não pode mudar cargos → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    admin = _add_member(owner_hdr, "admin@acme.com", role="admin")
    _add_member(owner_hdr, "plain@acme.com")
    member_hdr = _auth_header(_login("plain@acme.com")["access_token"])

    resp = client.put(
        f"/company/members/{admin['id']}/role",
        json={"company_role": "member"},
        headers=member_hdr,
    )
    assert resp.status_code == 403


def test_ac003_put_member_role_nao_rebaixa_ultimo_owner():
    """AC-003: rebaixar o último owner → 400."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])
    self_id = owner["user"]["id"]

    resp = client.put(
        f"/company/members/{self_id}/role",
        json={"company_role": "member"},
        headers=hdr,
    )
    assert resp.status_code == 400


def test_ac003_put_member_role_admin_nao_promove_admin():
    """AC-003: admin não pode promover member → admin → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _add_member(owner_hdr, "admin@acme.com", role="admin")
    _add_member(owner_hdr, "plain@acme.com")
    admin_hdr = _auth_header(_login("admin@acme.com")["access_token"])
    target = client.get("/company/members", headers=owner_hdr).json()
    plain = next(m for m in target if m["email"] == "plain@acme.com")

    resp = client.put(
        f"/company/members/{plain['id']}/role",
        json={"company_role": "admin"},
        headers=admin_hdr,
    )
    assert resp.status_code == 403


def test_ac003_put_member_role_admin_nao_rebaixa_owner():
    """AC-003: admin não pode rebaixar um owner (2+ owners) → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _add_member(owner_hdr, "admin@acme.com", role="admin")
    other_owner = _add_member(owner_hdr, "owner2@acme.com")
    client.put(
        f"/company/members/{other_owner['id']}/role",
        json={"company_role": "owner"},
        headers=owner_hdr,
    )
    admin_hdr = _auth_header(_login("admin@acme.com")["access_token"])

    resp = client.put(
        f"/company/members/{other_owner['id']}/role",
        json={"company_role": "member"},
        headers=admin_hdr,
    )
    assert resp.status_code == 403


def test_ac003_put_member_role_owner_nao_muda_proprio_cargo():
    """AC-003: owner não pode mudar o próprio cargo → 400."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])
    self_id = owner["user"]["id"]

    resp = client.put(
        f"/company/members/{self_id}/role",
        json={"company_role": "admin"},
        headers=hdr,
    )
    assert resp.status_code == 400


def test_ac003_put_member_role_fora_da_empresa_404():
    """AC-003: alvo fora da empresa → 404."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])

    other = _register(email="other@foo.com", company="Foo")
    other_id = other["user"]["id"]

    resp = client.put(
        f"/company/members/{other_id}/role",
        json={"company_role": "member"},
        headers=hdr,
    )
    assert resp.status_code == 404


# ---------------------------------------------------------------- AC-004


def test_ac004_delete_member_owner_remove():
    """AC-004: owner remove um member e ele sai da lista."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    member = _add_member(owner_hdr, "plain@acme.com")

    resp = client.delete(f"/company/members/{member['id']}", headers=owner_hdr)
    assert resp.status_code == 200, resp.text

    members = client.get("/company/members", headers=owner_hdr).json()
    assert all(m["id"] != member["id"] for m in members)
    assert client.get("/company", headers=owner_hdr).json()["members_count"] == 1


def test_ac004_delete_member_remove_memberships():
    """AC-004: remover membro remove as memberships de projetos."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    member = _add_member(owner_hdr, "plain@acme.com")

    proj = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=owner_hdr,
    ).json()
    client.post(
        f"/projects/{proj['id']}/members",
        json={"email": "plain@acme.com", "role": "member"},
        headers=owner_hdr,
    )
    assert client.get(f"/projects/{proj['id']}/members", headers=owner_hdr).json()

    client.delete(f"/company/members/{member['id']}", headers=owner_hdr)

    after = client.get(f"/projects/{proj['id']}/members", headers=owner_hdr).json()
    assert all(m["id"] != member["id"] for m in after)


def test_ac004_delete_self_400():
    """AC-004: remover a si mesmo → 400."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])
    self_id = owner["user"]["id"]

    resp = client.delete(f"/company/members/{self_id}", headers=hdr)
    assert resp.status_code == 400


def test_ac004_delete_ultimo_owner_400():
    """AC-004: remover o último owner → 400."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])
    self_id = owner["user"]["id"]

    resp = client.delete(f"/company/members/{self_id}", headers=hdr)
    assert resp.status_code == 400


def test_ac004_delete_admin_nao_remove_owner():
    """AC-004: admin não pode remover um owner (2+ owners) → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _add_member(owner_hdr, "admin@acme.com", role="admin")
    other_owner = _add_member(owner_hdr, "owner2@acme.com")
    client.put(
        f"/company/members/{other_owner['id']}/role",
        json={"company_role": "owner"},
        headers=owner_hdr,
    )
    admin_hdr = _auth_header(_login("admin@acme.com")["access_token"])

    resp = client.delete(f"/company/members/{other_owner['id']}", headers=admin_hdr)
    assert resp.status_code == 403


def test_ac004_delete_member_403():
    """AC-004: member não pode remover membros → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    target = _add_member(owner_hdr, "target@acme.com")
    _add_member(owner_hdr, "plain@acme.com")
    member_hdr = _auth_header(_login("plain@acme.com")["access_token"])

    resp = client.delete(f"/company/members/{target['id']}", headers=member_hdr)
    assert resp.status_code == 403


def test_ac004_delete_fora_da_empresa_404():
    """AC-004: alvo fora da empresa → 404."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])
    other = _register(email="other@foo.com", company="Foo")

    resp = client.delete(f"/company/members/{other['user']['id']}", headers=hdr)
    assert resp.status_code == 404
