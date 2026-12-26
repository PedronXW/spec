"""Carteira e medição de uso."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.billing.errors import BillingError, InsufficientCredits
from app.db.models import CreditWallet, UsageRecord


def ensure_wallet(db: Session, company_id: str) -> CreditWallet:
    wallet = db.scalar(
        select(CreditWallet).where(CreditWallet.company_id == company_id)
    )
    if wallet is None:
        wallet = CreditWallet(company_id=company_id, balance=0)
        db.add(wallet)
        db.commit()
        db.refresh(wallet)
    return wallet


def add_credits(db: Session, company_id: str, amount: int) -> CreditWallet:
    if amount <= 0:
        raise BillingError("quantidade de créditos deve ser positiva")
    wallet = ensure_wallet(db, company_id)
    wallet.balance += amount
    db.commit()
    db.refresh(wallet)
    return wallet


def charge(
    db: Session,
    company_id: str,
    kind: str,
    *,
    quantity: int = 1,
    cost: int = 1,
    metadata: dict | None = None,
) -> UsageRecord:
    if quantity <= 0 or cost < 0:
        raise BillingError("cobrança inválida")
    wallet = ensure_wallet(db, company_id)
    if wallet.balance < cost:
        raise InsufficientCredits(
            f"créditos insuficientes: saldo={wallet.balance} custo={cost}"
        )
    wallet.balance -= cost
    record = UsageRecord(
        company_id=company_id,
        kind=kind,
        quantity=quantity,
        cost=cost,
        meta=metadata or {},
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def usage_history(db: Session, company_id: str) -> list[UsageRecord]:
    return list(
        db.execute(
            select(UsageRecord)
            .where(UsageRecord.company_id == company_id)
            .order_by(UsageRecord.created_at, UsageRecord.kind)
        ).scalars()
    )
