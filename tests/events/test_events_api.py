"""F-018: Merovingian API (eventos e evidence)."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register(email: str, company: str) -> str:
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _hdr(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _project(token: str, repo_url: str) -> str:
    resp = client.post(
        "/projects",
        json={"name": "Core", "repo_url": repo_url, "type": "dev"},
        headers=_hdr(token),
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["id"]


def test_api_events_flow(target_repo):
    token = _register("events@acme.com", "Events")
    project_id = _project(token, target_repo)

    created = client.post(
        "/events",
        json={
            "project_id": project_id,
            "type": "neo.artifact.produced",
            "actor": "neo",
            "run_id": "run-1",
            "correlation_id": "corr-1",
            "payload": {"artifact": {"path": "app/x.py", "hash": "h1"}},
            "artifact_hash": "h1",
            "idempotency_key": "k1",
        },
        headers=_hdr(token),
    )
    assert created.status_code == 200, created.text
    event_id = created.json()["id"]

    duplicate = client.post(
        "/events",
        json={
            "project_id": project_id,
            "type": "neo.artifact.produced",
            "actor": "neo",
            "run_id": "run-1",
            "idempotency_key": "k1",
        },
        headers=_hdr(token),
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["id"] == event_id

    listed = client.get(
        f"/projects/{project_id}/events", params={"run_id": "run-1"}, headers=_hdr(token)
    )
    assert listed.status_code == 200, listed.text
    assert len(listed.json()) == 1
    assert listed.json()[0]["id"] == event_id

    evidence = client.get(
        f"/projects/{project_id}/runs/run-1/evidence", headers=_hdr(token)
    )
    assert evidence.status_code == 200, evidence.text
    body = evidence.json()
    assert body["run_id"] == "run-1"
    assert len(body["events"]) == 1
    assert body["artifacts"] == [{"path": "app/x.py", "hash": "h1"}]

    bad_extra = client.post(
        "/events",
        json={
            "project_id": project_id,
            "type": "x",
            "actor": "neo",
            "unexpected": 1,
        },
        headers=_hdr(token),
    )
    assert bad_extra.status_code == 422

    bad_long = client.post(
        "/events",
        json={
            "project_id": project_id,
            "type": "x",
            "actor": "neo",
            "run_id": "x" * 65,
        },
        headers=_hdr(token),
    )
    assert bad_long.status_code == 422

    other = _register("other-events@acme.com", "Other Events")
    denied = client.get(f"/projects/{project_id}/events", headers=_hdr(other))
    assert denied.status_code in (403, 404)
    denied_post = client.post(
        "/events",
        json={
            "project_id": project_id,
            "type": "x",
            "actor": "neo",
            "run_id": "r",
        },
        headers=_hdr(other),
    )
    assert denied_post.status_code in (403, 404)
