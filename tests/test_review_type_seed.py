"""Testes da S010 — ReviewType + seed."""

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


def _member_headers(owner):
    owner_hdr = _auth_header(owner["access_token"])
    client.post(
        "/company/members",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x", "company_role": "member"},
        headers=owner_hdr,
    )
    login = client.post(
        "/auth/login",
        json={"email": "plain@acme.com", "password": "Str0ngPass!x"},
    )
    return _auth_header(login.json()["access_token"])


def test_ac001_review_type_modelo():
    """AC-001: modelo ReviewType com campos e schema."""
    from app.domain.review import ReviewSeverity

    assert ReviewSeverity.critical.value == "critical"

    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    client.post("/review-types/seed", headers=hdr)
    listing = client.get("/review-types", headers=hdr).json()
    assert listing
    rt = listing[0]
    for field in ["slug", "name", "description", "prompt", "blocking_severities", "model", "temperature", "is_base", "enabled"]:
        assert field in rt


def test_ac002_seed_cria_8_bases():
    """AC-002: seed cria os 8 ReviewTypes base (idempotente)."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])

    resp = client.post("/review-types/seed", headers=hdr)
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert len(data) == 8

    slugs = {rt["slug"] for rt in data}
    assert slugs == {
        "security",
        "performance",
        "correctness",
        "quality",
        "tests",
        "compat",
        "product",
        "design",
    }
    assert all(rt["is_base"] for rt in data)


def test_ac003_get_review_types_lista():
    """AC-003: GET /review-types lista (autenticado)."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])
    client.post("/review-types/seed", headers=hdr)

    resp = client.get("/review-types", headers=hdr)
    assert resp.status_code == 200
    assert len(resp.json()) == 8

    # sem token → 401
    assert client.get("/review-types").status_code == 401


def test_ac004_post_review_types_owner_ok_member_403():
    """AC-004: POST /review-types owner/admin ok; member → 403."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    payload = {
        "slug": "custom",
        "name": "Custom Review",
        "description": "desc",
        "prompt": "revise isso",
        "blocking_severities": ["high"],
    }
    ok = client.post("/review-types", json=payload, headers=owner_hdr)
    assert ok.status_code == 200, ok.text
    assert ok.json()["slug"] == "custom"

    member_hdr = _member_headers(owner)
    denied = client.post("/review-types", json=payload, headers=member_hdr)
    assert denied.status_code == 403


def test_ac005_put_review_types_owner_ok_member_403():
    """AC-005: PUT /review-types/{slug} owner/admin ok; member → 403."""
    owner = _owner()
    owner_hdr = _auth_header(owner["access_token"])
    client.post("/review-types/seed", headers=owner_hdr)

    ok = client.put(
        "/review-types/security",
        json={"name": "Security V2", "blocking_severities": ["critical"]},
        headers=owner_hdr,
    )
    assert ok.status_code == 200, ok.text
    assert ok.json()["name"] == "Security V2"

    member_hdr = _member_headers(owner)
    denied = client.put(
        "/review-types/security",
        json={"name": "hack"},
        headers=member_hdr,
    )
    assert denied.status_code == 403


def test_ac006_seed_idempotente():
    """AC-006: seed 2x não duplica."""
    owner = _owner()
    hdr = _auth_header(owner["access_token"])

    first = client.post("/review-types/seed", headers=hdr)
    second = client.post("/review-types/seed", headers=hdr)
    assert first.status_code == 200
    assert second.status_code == 200
    assert len(first.json()) == 8
    assert len(second.json()) == 8

    listing = client.get("/review-types", headers=hdr).json()
    assert len(listing) == 8