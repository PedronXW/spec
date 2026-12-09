"""Testes da S003 — Onboarding de projetos (scan + ProjectConfig)."""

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


def _create_project(owner, repo_url, name="Core", type="dev"):
    return client.post(
        "/projects",
        json={"name": name, "repo_url": repo_url, "type": type},
        headers=_auth_header(owner["access_token"]),
    )


def test_ac001_post_projects_cria_projeto_persistido(target_repo):
    """AC-001: POST /projects cria projeto registrado na company."""
    owner = _owner()
    resp = _create_project(owner, target_repo)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["id"]
    assert data["name"] == "Core"
    assert data["repo_url"] == target_repo
    assert data["company_id"] == owner["user"]["company_id"]

    listing = client.get("/projects", headers=_auth_header(owner["access_token"]))
    assert listing.status_code == 200
    assert any(p["id"] == data["id"] for p in listing.json())


def test_ac002_scan_clona_e_gera_indice_de_conhecimento(target_repo):
    """AC-002: scan lê/clona o repo e produz índice com arquivos-chave."""
    owner = _owner()
    project = _create_project(owner, target_repo).json()
    resp = client.post(
        f"/projects/{project['id']}/scan",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    index = resp.json()["index"]
    assert "README.md" in index["files"]
    assert "ARCHITECTURE.md" in index["files"]
    assert any(f.startswith("docs/") for f in index["files"])
    assert any(f.startswith(".spec/") for f in index["files"])


def test_ac003_scan_detecta_tipo_de_projeto(target_repo):
    """AC-003: scan detecta linguagem/framework a partir dos deps."""
    owner = _owner()
    project = _create_project(owner, target_repo).json()
    resp = client.post(
        f"/projects/{project['id']}/scan",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    meta = resp.json()["index"]["metadata"]
    assert meta["language"] == "python"
    assert meta["framework"] == "fastapi"
    assert meta["has_pytest"] is True


def test_ac004_project_config_defaults(target_repo):
    """AC-004: ProjectConfig persistido com defaults e regras por tipo."""
    owner = _owner()
    project = _create_project(owner, target_repo, type="ml").json()
    config = client.get(
        f"/projects/{project['id']}/config",
        headers=_auth_header(owner["access_token"]),
    ).json()
    assert config["process_spec"] == ""
    assert config["merge_policy"] == "manual"
    assert config["battery_level"] == "full"
    assert config["types"]["ml"]["requires_product_design_review"] is False
    assert config["types"]["data_engineering"]["requires_product_design_review"] is False
    assert config["types"]["dev"]["requires_product_design_review"] is True


def test_ac005_get_put_config_owner_admin(target_repo):
    """AC-005: GET/PUT /projects/{id}/config (owner/admin) leem/atualizam."""
    owner = _owner()
    project = _create_project(owner, target_repo).json()
    project_id = project["id"]
    hdr = _auth_header(owner["access_token"])

    update = client.put(
        f"/projects/{project_id}/config",
        json={
            "process_spec": "Sempre TDD, revisão obrigatória.",
            "merge_policy": "auto",
            "battery_level": "reduced",
        },
        headers=hdr,
    )
    assert update.status_code == 200, update.text
    assert update.json()["process_spec"] == "Sempre TDD, revisão obrigatória."
    assert update.json()["merge_policy"] == "auto"
    assert update.json()["battery_level"] == "reduced"

    fetched = client.get(f"/projects/{project_id}/config", headers=hdr)
    assert fetched.json()["process_spec"] == "Sempre TDD, revisão obrigatória."


def test_ac005_put_config_member_403(target_repo):
    """AC-005: member sem permissão não pode alterar/ler config (403)."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    project = _create_project(owner, target_repo).json()
    project_id = project["id"]

    client.post(
        "/company/members",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    plain = client.post(
        "/auth/login",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x"},
    ).json()
    plain_hdr = _auth_header(plain["access_token"])

    put = client.put(f"/projects/{project_id}/config", json={"process_spec": "hack"}, headers=plain_hdr)
    assert put.status_code == 403

    get = client.get(f"/projects/{project_id}/config", headers=plain_hdr)
    assert get.status_code == 403

    scan = client.post(f"/projects/{project_id}/scan", headers=plain_hdr)
    assert scan.status_code == 403


def test_ac006_rescan_manual_idempotente_atualiza_indice(target_repo):
    """AC-006: re-scan manual é idempotente e atualiza o índice."""
    owner = _owner()
    project = _create_project(owner, target_repo).json()
    project_id = project["id"]
    hdr = _auth_header(owner["access_token"])

    first = client.post(f"/projects/{project_id}/scan", headers=hdr)
    assert first.status_code == 200
    first_index = first.json()["index"]

    second = client.post(f"/projects/{project_id}/scan", headers=hdr)
    assert second.status_code == 200
    assert second.json()["index"]["files"] == first_index["files"]
    assert second.json()["index"]["scanned_at"] >= first_index["scanned_at"]


def test_scan_repo_url_inseguro_rejeitado(target_repo):
    """Segurança: repo_url com scheme/transporte perigoso → scan 400."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])

    for bad in [
        "ext::sh -c 'echo pwned'",
        "file:///etc",
        "-upload-pack=foo",
        "http://169.254.169.254/latest/meta-data",
    ]:
        project = _create_project(owner, bad).json()
        resp = client.post(f"/projects/{project['id']}/scan", headers=owner_hdr)
        assert resp.status_code == 400, f"{bad}: {resp.text}"


def test_scan_cross_company_404(target_repo):
    """Multi-tenancy: scan de projeto de outra company → 404."""
    owner_a = _owner()
    project_a = _create_project(owner_a, target_repo).json()

    owner_b = _register(email="b@beta.com", company="CompanyB").json()
    b_hdr = _auth_header(owner_b["access_token"])

    resp = client.post(f"/projects/{project_a['id']}/scan", headers=b_hdr)
    assert resp.status_code == 404


def test_member_nao_cria_projeto_403(target_repo):
    """RBAC: member da company não pode criar projeto (só owner/admin)."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])

    client.post(
        "/company/members",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    plain = client.post(
        "/auth/login",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x"},
    ).json()
    plain_hdr = _auth_header(plain["access_token"])

    resp = client.post(
        "/projects",
        json={"name": "Core", "repo_url": target_repo, "type": "dev"},
        headers=plain_hdr,
    )
    assert resp.status_code == 403