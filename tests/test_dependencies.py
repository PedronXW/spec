"""Dependências: start/approve bloqueiam; status blocked."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _owner(email="dep@acme.com"):
    return client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": "Acme"},
    ).json()


def _project(owner, name="Core"):
    return client.post(
        "/projects",
        json={"name": name, "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    ).json()


def _demand(owner, project_id, title="d", depends_on=None):
    return client.post(
        "/demands",
        json={
            "title": title,
            "description": "x",
            "project_id": project_id,
            "depends_on": depends_on or [],
        },
        headers={"Authorization": f"Bearer {owner['access_token']}"},
    ).json()


def _set_status(demand_id, status, test_results=None):
    from app.db.session import SessionLocal
    from app.repositories.demand import DemandRepository

    with SessionLocal() as db:
        row = DemandRepository(db).get_by_id(demand_id)
        row.status = status
        if test_results is not None:
            row.test_results = test_results
        db.commit()


def _hdr(owner):
    return {"Authorization": f"Bearer {owner['access_token']}"}


def test_start_blocks_on_unapproved_dependency():
    owner = _owner("dep1@acme.com")
    project = _project(owner)
    d1 = _demand(owner, project["id"], "d1")
    d2 = _demand(owner, project["id"], "d2", [d1["id"]])

    resp = client.post(f"/demands/{d2['id']}/start", headers=_hdr(owner))

    assert resp.status_code == 409, resp.text
    got = client.get(f"/demands/{d2['id']}", headers=_hdr(owner)).json()
    assert got["status"] == "blocked"
    assert d1["id"] in got["blocked_reason"]
    assert got["depends_on"] == [d1["id"]]


def test_start_allows_after_dependency_approved():
    owner = _owner("dep2@acme.com")
    project = _project(owner)
    d1 = _demand(owner, project["id"], "d1")
    d2 = _demand(owner, project["id"], "d2", [d1["id"]])
    _set_status(d1["id"], "approved")

    resp = client.post(f"/demands/{d2['id']}/start", headers=_hdr(owner))

    assert resp.status_code == 200, resp.text
    got = client.get(f"/demands/{d2['id']}", headers=_hdr(owner)).json()
    assert "dependências" not in got["blocked_reason"]


def test_approve_blocks_on_unapproved_dependency():
    owner = _owner("dep3@acme.com")
    project = _project(owner)
    d1 = _demand(owner, project["id"], "d1")
    d2 = _demand(owner, project["id"], "d2", [d1["id"]])
    _set_status(d2["id"], "in_review", [{"ac_id": "1", "status": "ok", "detail": "ok"}])

    resp = client.post(f"/demands/{d2['id']}/review/approve", headers=_hdr(owner))

    assert resp.status_code == 409, resp.text
    assert "dependências" in resp.json()["detail"]


def test_create_rejects_dependency_from_other_project():
    owner = _owner("dep4@acme.com")
    p1 = _project(owner, "Core")
    p2 = _project(owner, "Other")
    other = _demand(owner, p2["id"], "other")

    resp = client.post(
        "/demands",
        json={
            "title": "d",
            "description": "x",
            "project_id": p1["id"],
            "depends_on": [other["id"]],
        },
        headers=_hdr(owner),
    )

    assert resp.status_code == 404, resp.text
