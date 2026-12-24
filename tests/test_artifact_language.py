"""Config: artifact_language default en, com override por projeto."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def _register(email="lang@acme.com", company="Lang"):
    resp = client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": company},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_artifact_language_defaults_to_english(target_repo):
    owner = _register()
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": target_repo, "type": "dev"},
        headers=hdr,
    ).json()

    config = client.get(f"/projects/{project['id']}/config", headers=hdr)

    assert config.status_code == 200, config.text
    assert config.json()["artifact_language"] == "en"


def test_artifact_language_can_be_overridden(target_repo):
    owner = _register("lang2@acme.com", "Lang2")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": target_repo, "type": "dev"},
        headers=hdr,
    ).json()

    resp = client.put(
        f"/projects/{project['id']}/config",
        json={"artifact_language": "pt"},
        headers=hdr,
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["artifact_language"] == "pt"
