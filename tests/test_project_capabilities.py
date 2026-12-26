"""F-024: capability flags por projeto."""

from fastapi.testclient import TestClient

from app.domain.capabilities import DEFAULT_CAPABILITIES, capability_enabled
from app.main import app

client = TestClient(app)


def _register() -> str:
    resp = client.post(
        "/auth/register",
        json={
            "email": "caps@acme.com",
            "password": "Str0ngPass!x",
            "company_name": "Caps",
        },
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


def test_defaults(target_repo):
    token = _register()
    project_id = _project(token, target_repo)
    config = client.get(f"/projects/{project_id}/config", headers=_hdr(token))
    assert config.status_code == 200, config.text
    assert config.json()["capabilities"] == DEFAULT_CAPABILITIES


def test_update_and_validation(target_repo):
    token = _register()
    project_id = _project(token, target_repo)

    updated = client.put(
        f"/projects/{project_id}/config",
        json={"capabilities": {"autonomous": False, "audit_export": True}},
        headers=_hdr(token),
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["capabilities"]["autonomous"] is False
    assert updated.json()["capabilities"]["audit_export"] is True
    assert updated.json()["capabilities"]["assembly"] is True

    fetched = client.get(f"/projects/{project_id}/config", headers=_hdr(token))
    assert fetched.json()["capabilities"]["autonomous"] is False

    unknown = client.put(
        f"/projects/{project_id}/config",
        json={"capabilities": {"unknown": True}},
        headers=_hdr(token),
    )
    assert unknown.status_code in (400, 422)

    bad_type = client.put(
        f"/projects/{project_id}/config",
        json={"capabilities": {"autonomous": "yes"}},
        headers=_hdr(token),
    )
    assert bad_type.status_code in (400, 422)


def test_helper():
    assert capability_enabled({}, "autonomous") is True
    assert capability_enabled({"capabilities": {"autonomous": False}}, "autonomous") is False
    assert capability_enabled({"capabilities": {"audit_export": True}}, "audit_export") is True
