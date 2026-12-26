"""F-040: entitlements e créditos."""

import pytest
from sqlalchemy import select

from app.billing.plans import plans, plan_entitlements
from app.billing.service import (
    BillingError,
    InsufficientCredits,
    add_credits,
    charge,
    ensure_wallet,
    usage_history,
)
from app.db.models import Company, UsageRecord
from app.db.session import SessionLocal


def _company() -> str:
    with SessionLocal() as db:
        company = Company(name="Acme")
        db.add(company)
        db.commit()
        return company.id


def test_plans():
    assert "free" in plans()
    assert plan_entitlements("free")["autonomous"] is False
    assert plan_entitlements("pro")["autonomous"] is True
    with pytest.raises(BillingError):
        plan_entitlements("unknown")


def test_wallet_and_charge():
    company_id = _company()
    with SessionLocal() as db:
        wallet = ensure_wallet(db, company_id)
        assert wallet.balance == 0
        assert add_credits(db, company_id, 100).balance == 100
        record = charge(db, company_id, "tokens", quantity=10, cost=30)
        assert record.cost == 30
        assert ensure_wallet(db, company_id).balance == 70
        assert record.kind == "tokens"


def test_insufficient_credits():
    company_id = _company()
    with SessionLocal() as db:
        add_credits(db, company_id, 10)
        with pytest.raises(InsufficientCredits):
            charge(db, company_id, "tokens", cost=11)
        assert ensure_wallet(db, company_id).balance == 10
        assert db.scalar(select(UsageRecord).where(UsageRecord.company_id == company_id)) is None


def test_usage_history():
    company_id = _company()
    with SessionLocal() as db:
        add_credits(db, company_id, 100)
        charge(db, company_id, "tokens", quantity=1, cost=5)
        charge(db, company_id, "run", quantity=1, cost=2)
        rows = usage_history(db, company_id)
        assert [row.kind for row in rows] == ["tokens", "run"]
