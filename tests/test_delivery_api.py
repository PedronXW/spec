"""F-042: delivery API wiring."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register(email="delivery@acme.com", company="Delivery") -> str:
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


def _payload(content="X = 1\n") -> dict:
    return {
        "summary": "feature",
        "acceptance_criteria": [{"id": "AC-001", "title": "a"}],
        "contract": {"x": 1},
        "test_plan": [{"id": "TC-1", "ac_id": "AC-001", "test_kind": "behavioral"}],
        "implementation": [{"path": "app/x.py", "content": content}],
        "target_files": ["app/x.py"],
    }


def test_clean_delivery(target_repo):
    token = _register()
    project_id = _project(token, target_repo)

    resp = client.post(
        f"/projects/{project_id}/deliveries", json=_payload(), headers=_hdr(token)
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "approved_for_dev_review"
    assert body["applied"] == ["app/x.py"]

    events = client.get(
        f"/projects/{project_id}/events",
        params={"run_id": body["run_id"]},
        headers=_hdr(token),
    ).json()
    types = {event["type"] for event in events}
    assert {"delivery.started", "oracle.spec.produced", "morpheus.plan.ready", "smith.verdict", "neo.applied", "delivery.completed"} <= types

    evidence = client.get(
        f"/projects/{project_id}/runs/{body['run_id']}/evidence", headers=_hdr(token)
    )
    assert evidence.status_code == 200
    assert evidence.json()["artifacts"][0]["path"] == "app/x.py"


def test_blocked_delivery(target_repo):
    token = _register("blocked@acme.com", "Blocked")
    project_id = _project(token, target_repo)
    resp = client.post(
        f"/projects/{project_id}/deliveries",
        json=_payload("def broken(:\n"),
        headers=_hdr(token),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["status"] == "changes_required"
    assert body["applied"] == []
    events = client.get(
        f"/projects/{project_id}/events",
        params={"run_id": body["run_id"]},
        headers=_hdr(token),
    ).json()
    assert "delivery.blocked" in {event["type"] for event in events}


def test_cross_tenant_denied(target_repo):
    owner = _register("owner-del@acme.com", "Owner Del")
    other = _register("other-del@acme.com", "Other Del")
    project_id = _project(owner, target_repo)
    resp = client.post(
        f"/projects/{project_id}/deliveries",
        json=_payload(),
        headers=_hdr(other),
    )
    assert resp.status_code == 404
