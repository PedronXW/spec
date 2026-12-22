"""Preview: start permitido em reviewed e parado ao aprovar/rejeitar."""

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


def _project(owner):
    resp = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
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
    from app.db.session import SessionLocal
    from app.repositories.demand import DemandRepository

    with SessionLocal() as db:
        demand = DemandRepository(db).get_by_id(demand_id)
        demand.status = status
        if status == "reviewed":
            demand.test_results = [{"ac_id": "1", "status": "ok", "detail": "suite ok"}]
        db.commit()


def test_preview_start_at_reviewed_and_stopped_on_approve():
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "reviewed")
    hdr = _auth_header(owner["access_token"])

    start = client.post(f"/demands/{demand['id']}/preview/start", headers=hdr)
    assert start.status_code == 200, start.text
    assert start.json()["status"] == "running"

    assert client.post(f"/demands/{demand['id']}/review/start", headers=hdr).status_code == 200
    assert client.post(f"/demands/{demand['id']}/review/approve", headers=hdr).status_code == 200

    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["preview"]["status"] == "stopped"


def test_preview_stopped_on_reject():
    owner = _owner()
    project = _project(owner)
    demand = _demand(owner, project["id"])
    _set_status(demand["id"], "reviewed")
    hdr = _auth_header(owner["access_token"])

    assert client.post(f"/demands/{demand['id']}/preview/start", headers=hdr).status_code == 200
    assert client.post(f"/demands/{demand['id']}/review/start", headers=hdr).status_code == 200
    reject = client.post(
        f"/demands/{demand['id']}/review/reject",
        json={"feedback": "ajustar"},
        headers=hdr,
    )
    assert reject.status_code == 200, reject.text
    data = client.get(f"/demands/{demand['id']}", headers=hdr).json()
    assert data["preview"]["status"] == "stopped"
