"""F-066: Company unificada em Organization."""

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.models import Company, Organization, User
from app.db.session import Base, SessionLocal
from app.main import app

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_company_is_organization_alias():
    assert Company is Organization
    assert "companies" not in Base.metadata.tables
    assert "organizations" in Base.metadata.tables


def test_register_creates_only_organization():
    response = client.post(
        "/auth/register",
        json={
            "email": "unity@acme.com",
            "password": "Str0ngPass!x",
            "company_name": "Unity Corp",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["user"]["company_id"] == body["user"]["organization_id"]

    with SessionLocal() as db:
        organizations = db.scalar(select(func.count()).select_from(Organization)) or 0
        users = db.scalar(select(func.count()).select_from(User)) or 0
        assert organizations == 1
        assert users == 1
        org = db.scalar(select(Organization))
        assert org is not None and org.name == "Unity Corp"


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-066-unify-tenancy.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
