"""Testes da S004 — Demandas + disparo Celery."""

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


def _project(owner, repo_url="https://github.com/acme/core", name="Core"):
    resp = client.post(
        "/projects",
        json={"name": name, "repo_url": repo_url, "type": "dev"},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _create_demand(owner, project_id, title="Implementar X"):
    return client.post(
        "/demands",
        json={"title": title, "description": "Descrição da demanda", "project_id": project_id},
        headers=_auth_header(owner["access_token"]),
    )


def test_ac001_post_demands_cria_demanda_created():
    """AC-001: POST /demands cria demanda persistida vinculada ao projeto (status created)."""
    owner = _owner()
    project = _project(owner)
    resp = _create_demand(owner, project["id"])
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["id"]
    assert data["title"] == "Implementar X"
    assert data["project_id"] == project["id"]
    assert data["status"] == "created"
    assert data["company_id"] == owner["user"]["company_id"]


def test_ac002_start_cria_job_queued_e_enfileira_celery():
    """AC-002: POST /demands/{id}/start cria Job persistido e enfileira."""
    owner = _owner()
    project = _project(owner)
    demand = _create_demand(owner, project["id"]).json()

    resp = client.post(
        f"/demands/{demand['id']}/start",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200, resp.text
    job = resp.json()
    assert job["demand_id"] == demand["id"]

    # job persistido no DB
    from app.db.session import SessionLocal
    from app.repositories.demand import JobRepository

    with SessionLocal() as db:
        persisted = JobRepository(db).get_latest(demand["id"])
        assert persisted is not None
        assert persisted.demand_id == demand["id"]


def test_ac003_celery_eager_atualiza_status_da_demanda(target_repo):
    """AC-003: task Celery (eager) executa e avança a demanda até classified."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _create_demand(owner, project["id"]).json()

    resp = client.post(
        f"/demands/{demand['id']}/start",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 200

    # eager executa síncrono até o fim da esteira: demand analyzed, job completed
    fetched = client.get(
        f"/demands/{demand['id']}",
        headers=_auth_header(owner["access_token"]),
    ).json()
    assert "analyzed" in fetched["status_history"]
    assert fetched["latest_job"]["status"] == "completed"


def test_ac004_get_demands_retorna_demanda_e_job(target_repo):
    """AC-004: GET /demands/{id} retorna demanda com status e job recente."""
    owner = _owner()
    project = _project(owner, target_repo)
    demand = _create_demand(owner, project["id"]).json()
    hdr = _auth_header(owner["access_token"])

    client.post(f"/demands/{demand['id']}/start", headers=hdr)
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["id"] == demand["id"]
    assert data["status"]
    assert data["latest_job"] is not None
    assert data["latest_job"]["demand_id"] == demand["id"]


def test_ac005_list_demands_por_projeto():
    """AC-005: GET /demands?project_id= lista demandas do projeto."""
    owner = _owner()
    project = _project(owner)
    hdr = _auth_header(owner["access_token"])

    _create_demand(owner, project["id"], title="T1")
    _create_demand(owner, project["id"], title="T2")

    resp = client.get(f"/demands?project_id={project['id']}", headers=hdr)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


def test_ac006_multi_tenancy_demanda_de_outra_company_404():
    """AC-006: member da Company A não vê demanda de outra company (404)."""
    owner_a = _owner()
    project_a = _project(owner_a)
    demand_a = _create_demand(owner_a, project_a["id"]).json()

    owner_b = _register(email="b@beta.com", company="CompanyB").json()
    b_hdr = _auth_header(owner_b["access_token"])

    resp = client.get(f"/demands/{demand_a['id']}", headers=b_hdr)
    assert resp.status_code == 404

    resp_start = client.post(f"/demands/{demand_a['id']}/start", headers=b_hdr)
    assert resp_start.status_code == 404


def test_member_sem_acesso_ao_projeto_nao_cria_demanda():
    """RBAC: member da company sem membership no projeto → 403 ao criar demanda."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    project = _project(owner)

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
        "/demands",
        json={"title": "X", "description": "Y", "project_id": project["id"]},
        headers=plain_hdr,
    )
    assert resp.status_code == 403


def test_member_com_membership_pode_criar_demanda():
    """RBAC: member COM membership no projeto pode criar demanda (200)."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    project = _project(owner)

    client.post(
        "/company/members",
        json={"email": "dev@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    client.post(
        f"/projects/{project['id']}/members",
        json={"email": "dev@acme.com", "role": "member"},
        headers=owner_hdr,
    )
    dev = client.post(
        "/auth/login",
        json={"email": "dev@acme.com", "password": "Str0ngPass!x"},
    ).json()
    dev_hdr = _auth_header(dev["access_token"])

    resp = client.post(
        "/demands",
        json={"title": "T", "description": "D", "project_id": project["id"]},
        headers=dev_hdr,
    )
    assert resp.status_code == 200, resp.text


def test_member_de_outro_projeto_nao_cria_demanda():
    """RBAC: member com membership em projeto B não cria demanda no projeto A (403)."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    proj_a = _project(owner, name="ProjA")
    proj_b = _project(owner, name="ProjB")

    client.post(
        "/company/members",
        json={"email": "dev@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    client.post(
        f"/projects/{proj_b['id']}/members",
        json={"email": "dev@acme.com", "role": "member"},
        headers=owner_hdr,
    )
    dev = client.post(
        "/auth/login",
        json={"email": "dev@acme.com", "password": "Str0ngPass!x"},
    ).json()
    dev_hdr = _auth_header(dev["access_token"])

    resp = client.post(
        "/demands",
        json={"title": "T", "description": "D", "project_id": proj_a["id"]},
        headers=dev_hdr,
    )
    assert resp.status_code == 403


def test_start_demanda_inexistente_404():
    """404 ao disparar demanda que não existe."""
    owner = _owner()
    resp = client.post(
        "/demands/does-not-exist/start",
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 404


def test_titulo_vazio_422():
    """422 para demanda com título vazio."""
    owner = _owner()
    project = _project(owner)
    resp = client.post(
        "/demands",
        json={"title": "   ", "description": "D", "project_id": project["id"]},
        headers=_auth_header(owner["access_token"]),
    )
    assert resp.status_code == 422