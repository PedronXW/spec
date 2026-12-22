"""AC-001..005: reviews mínimas para código e gate de testes verdes."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.pipeline.nodes import review_battery as module
from app.pipeline.state import PipelineState

client = TestClient(app)

REQUIRED = {"security", "correctness", "tests", "quality"}


def _owner(email="gate@acme.com"):
    return client.post(
        "/auth/register",
        json={"email": email, "password": "Str0ngPass!x", "company_name": "Acme"},
    ).json()


def _state(company_id, kind, slugs):
    return PipelineState(
        demand_id="d",
        project_id="p",
        company_id=company_id,
        title="t",
        description="d",
        kind=kind,
        knowledge={"review_slugs": slugs},
        status="pr_ready",
    )


def _seed(hdr):
    resp = client.post("/review-types/seed", headers=hdr)
    assert resp.status_code == 200, resp.text


def test_code_empty_reviews_gets_required():
    owner = _owner("gate1@acme.com")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    _seed(hdr)

    selected = module._selected_review_types(
        _state(owner["user"]["company_id"], "code", [])
    )

    assert [item["slug"] for item in selected] == [
        "security",
        "correctness",
        "tests",
        "quality",
    ]


@pytest.mark.parametrize("kind", ["docs", "infra"])
def test_non_code_empty_reviews_stays_empty(kind):
    owner = _owner(f"gate2-{kind}@acme.com")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    _seed(hdr)

    selected = module._selected_review_types(
        _state(owner["user"]["company_id"], kind, [])
    )

    assert selected == []


def test_explicit_selection_preserved():
    owner = _owner("gate3@acme.com")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    _seed(hdr)

    selected = module._selected_review_types(
        _state(owner["user"]["company_id"], "code", ["security", "compat"])
    )

    assert [item["slug"] for item in selected] == ["security", "compat"]


def test_disabled_base_review_is_skipped():
    owner = _owner("gate3b@acme.com")
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    _seed(hdr)
    resp = client.put("/review-types/quality", json={"enabled": False}, headers=hdr)
    assert resp.status_code == 200, resp.text

    selected = module._selected_review_types(
        _state(owner["user"]["company_id"], "code", [])
    )

    assert [item["slug"] for item in selected] == ["security", "correctness", "tests"]


def _demand_in_review(owner):
    hdr = {"Authorization": f"Bearer {owner['access_token']}"}
    project = client.post(
        "/projects",
        json={"name": "Core", "repo_url": "https://github.com/acme/core", "type": "dev"},
        headers=hdr,
    ).json()
    demand = client.post(
        "/demands",
        json={"title": "t", "description": "d", "project_id": project["id"]},
        headers=hdr,
    ).json()

    from app.db.session import SessionLocal
    from app.repositories.demand import DemandRepository

    with SessionLocal() as db:
        row = DemandRepository(db).get_by_id(demand["id"])
        row.status = "in_review"
        db.commit()

    return hdr, demand["id"]


def _set_tests(demand_id, results):
    from app.db.session import SessionLocal
    from app.repositories.demand import DemandRepository

    with SessionLocal() as db:
        row = DemandRepository(db).get_by_id(demand_id)
        row.test_results = results
        db.commit()


def test_approve_blocks_red_tests():
    owner = _owner("gate4@acme.com")
    hdr, demand_id = _demand_in_review(owner)
    _set_tests(demand_id, [{"ac_id": "1", "status": "fail", "detail": "boom"}])

    resp = client.post(f"/demands/{demand_id}/review/approve", headers=hdr)

    assert resp.status_code == 409
    assert resp.json()["detail"] == "testes não estão verdes"
    assert client.get(f"/demands/{demand_id}", headers=hdr).json()["status"] == "in_review"


def test_approve_blocks_empty_tests():
    owner = _owner("gate4b@acme.com")
    hdr, demand_id = _demand_in_review(owner)
    _set_tests(demand_id, [])

    resp = client.post(f"/demands/{demand_id}/review/approve", headers=hdr)

    assert resp.status_code == 409
    assert resp.json()["detail"] == "testes não estão verdes"


def test_approve_allows_green_tests():
    owner = _owner("gate5@acme.com")
    hdr, demand_id = _demand_in_review(owner)
    _set_tests(demand_id, [{"ac_id": "1", "status": "ok", "detail": "ok"}])

    resp = client.post(f"/demands/{demand_id}/review/approve", headers=hdr)

    assert resp.status_code == 200, resp.text
    data = client.get(f"/demands/{demand_id}", headers=hdr).json()
    assert data["status"] == "approved"
