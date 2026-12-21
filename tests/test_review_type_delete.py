"""Testes da F-006 — DELETE /review-types/{slug} (AC-005).

AC-005: remove o tipo de revisão da empresa (owner/admin) e limpa o slug
órfão de todos os ProjectConfig da empresa; 404 se não pertence à empresa.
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


def _seed(owner_hdr):
    resp = client.post("/review-types/seed", headers=owner_hdr)
    assert resp.status_code == 200, resp.text


def test_ac005_delete_review_type_remove_e_limpa_slugs():
    """AC-005: delete remove do catálogo e limpa review_slugs dos projetos."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])
    _seed(hdr)

    proj = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=hdr,
    ).json()
    cfg = client.put(
        f"/projects/{proj['id']}/config",
        json={"review_slugs": ["security", "correctness"]},
        headers=hdr,
    )
    assert cfg.status_code == 200, cfg.text
    assert cfg.json()["review_slugs"] == ["security", "correctness"]

    resp = client.delete("/review-types/security", headers=hdr)
    assert resp.status_code == 200, resp.text

    slugs = {rt["slug"] for rt in client.get("/review-types", headers=hdr).json()}
    assert "security" not in slugs

    config = client.get(f"/projects/{proj['id']}/config", headers=hdr).json()
    assert "security" not in config["review_slugs"]
    assert config["review_slugs"] == ["correctness"]


def test_ac005_delete_review_type_member_403():
    """AC-005: member → 403."""
    owner = _register()
    owner_hdr = _auth_header(owner["access_token"])
    _seed(owner_hdr)
    client.post(
        "/company/members",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    member = client.post(
        "/auth/login", json={"email": "plain@acme.com", "password": "Str0ngPass!x"}
    ).json()
    member_hdr = _auth_header(member["access_token"])

    resp = client.delete("/review-types/security", headers=member_hdr)
    assert resp.status_code == 403


def test_ac005_delete_review_type_outra_empresa_404():
    """AC-005: slug de outra empresa → 404."""
    owner_a = _register()
    hdr_a = _auth_header(owner_a["access_token"])
    _seed(hdr_a)

    owner_b = _register(email="owner@beta.com", company="Beta")
    hdr_b = _auth_header(owner_b["access_token"])

    resp = client.delete("/review-types/security", headers=hdr_b)
    assert resp.status_code == 404


def test_ac005_delete_review_type_inexistente_404():
    """AC-005: slug inexistente na empresa → 404."""
    owner = _register()
    hdr = _auth_header(owner["access_token"])

    resp = client.delete("/review-types/nao-existe", headers=hdr)
    assert resp.status_code == 404
