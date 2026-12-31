"""Testes da S012 — Preview environment."""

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


def _project(owner, repo_url="https://github.com/acme/core"):
    resp = client.post(
        "/projects",
        json={"name": "Core", "repo_url": repo_url, "type": "dev"},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _demand(owner, project_id):
    resp = client.post(
        "/demands",
        json={"title": "Implementar X", "description": "desc", "project_id": project_id},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _set_status(demand_id, status):
    """Ajusta o status da demanda diretamente no DB."""
    from app.db.session import SessionLocal
    from app.repositories.demand import DemandRepository

    with SessionLocal() as db:
        demand = DemandRepository(db).get_by_id(demand_id)
        demand.status = status
        db.commit()


def test_ac001_preview_provider_abc_e_local():
    """AC-001: PreviewProvider ABC + LocalPreviewProvider."""
    from app.repositories.external.preview_base import PreviewProvider
    from app.repositories.external.preview_local import LocalPreviewProvider

    assert issubclass(LocalPreviewProvider, PreviewProvider)

    provider = LocalPreviewProvider()
    info = provider.start("demand-123")
    assert info["status"] == "running"
    assert info["url"].startswith("local://")
    assert info["token"]
    provider.stop("demand-123")


def test_ac002_preview_start_persiste():
    """AC-002: POST preview/start inicia e persiste preview{url,token,status}."""
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "pr_ready")
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/preview/start", headers=hdr)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["status"] == "running"
    assert data["url"].startswith("local://")
    assert data["token"]


def test_ac003_url_contem_token():
    """AC-003: URL do preview contém um token por demanda."""
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "pr_ready")
    hdr = _auth_header(owner["access_token"])

    data = client.post(f"/demands/{demand['id']}/preview/start", headers=hdr).json()
    assert data["token"] in data["url"]


def test_ac004_get_demands_expoe_preview():
    """AC-004: GET /demands/{id} expõe preview."""
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "pr_ready")
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/preview/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["preview"]["status"] == "running"
    assert data["preview"]["url"]


def test_ac005_preview_stop():
    """AC-005: POST preview/stop encerra (stopped)."""
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "pr_ready")
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/preview/start", headers=hdr)
    resp = client.post(f"/demands/{demand['id']}/preview/stop", headers=hdr)
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "stopped"


def test_ac006_preview_start_nao_pr_ready_erro():
    """AC-006: preview/start em demanda não-pr_ready → erro."""
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])  # status created
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/preview/start", headers=hdr)
    assert resp.status_code == 409


def test_preview_double_start_409():
    """Double start: preview já rodando → 409 (não gera novo token)."""
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "pr_ready")
    hdr = _auth_header(owner["access_token"])

    first = client.post(f"/demands/{demand['id']}/preview/start", headers=hdr)
    assert first.status_code == 200
    first_token = first.json()["token"]

    second = client.post(f"/demands/{demand['id']}/preview/start", headers=hdr)
    assert second.status_code == 409

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["preview"]["token"] == first_token


def test_preview_stop_sem_start_409():
    """Stop sem preview rodando → 409."""
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "pr_ready")
    hdr = _auth_header(owner["access_token"])

    resp = client.post(f"/demands/{demand['id']}/preview/stop", headers=hdr)
    assert resp.status_code == 409


def test_preview_cross_company_404():
    """Preview de demanda de outra company → 404."""
    owner_a = _owner()
    project_a = _project(owner_a)
    demand_a = _demand(owner_a, project_a["id"])
    _set_status(demand_a["id"], "pr_ready")

    owner_b = _register(email="b@beta.com", company="CompanyB").json()
    b_hdr = _auth_header(owner_b["access_token"])

    start = client.post(f"/demands/{demand_a['id']}/preview/start", headers=b_hdr)
    assert start.status_code == 404
    stop = client.post(f"/demands/{demand_a['id']}/preview/stop", headers=b_hdr)
    assert stop.status_code == 404