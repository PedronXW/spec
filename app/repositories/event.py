"""Repositório do event store append-only."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import EventRecord


class EventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def find_idempotent(
        self, company_id: str, project_id: str, idempotency_key: str
    ) -> EventRecord | None:
        return self.db.execute(
            select(EventRecord).where(
                EventRecord.company_id == company_id,
                EventRecord.project_id == project_id,
                EventRecord.idempotency_key == idempotency_key,
            )
        ).scalar_one_or_none()

    def add(self, record: EventRecord) -> EventRecord:
        self.db.add(record)
        return record

    def list(
        self,
        *,
        company_id: str,
        project_id: str,
        run_id: str | None = None,
        correlation_id: str | None = None,
        after_seq: int = 0,
        limit: int = 100,
    ) -> list[EventRecord]:
        statement = (
            select(EventRecord)
            .where(
                EventRecord.company_id == company_id,
                EventRecord.project_id == project_id,
                EventRecord.seq > after_seq,
            )
            .order_by(EventRecord.seq)
            .limit(limit)
        )
        if run_id is not None:
            statement = statement.where(EventRecord.run_id == run_id)
        if correlation_id is not None:
            statement = statement.where(EventRecord.correlation_id == correlation_id)
        return list(self.db.execute(statement).scalars())

    def refresh(self, record: EventRecord) -> None:
        self.db.refresh(record)
