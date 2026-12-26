"""Merovingian: append-only event store, replay and evidence pack."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.contracts import Event, EvidencePack, ReviewVerdict
from app.db.models import EventRecord

PAGE_SIZE = 500


def record_to_contract(record: EventRecord) -> Event:
    return Event(
        type=record.type,
        actor=record.actor,
        tenant_id=record.company_id,
        project_id=record.project_id,
        run_id=record.run_id,
        correlation_id=record.correlation_id,
        payload=record.payload or {},
        artifact_hash=record.artifact_hash,
        created_at=record.created_at.isoformat() if record.created_at else "",
    )


def _find_idempotent(
    db: Session, company_id: str, project_id: str, idempotency_key: str
) -> EventRecord | None:
    return db.execute(
        select(EventRecord).where(
            EventRecord.company_id == company_id,
            EventRecord.project_id == project_id,
            EventRecord.idempotency_key == idempotency_key,
        )
    ).scalar_one_or_none()


def append_event(
    db: Session,
    *,
    company_id: str,
    project_id: str,
    event: Event,
    idempotency_key: str | None = None,
) -> EventRecord:
    if idempotency_key:
        existing = _find_idempotent(db, company_id, project_id, idempotency_key)
        if existing is not None:
            return existing

    record = EventRecord(
        company_id=company_id,
        project_id=project_id,
        run_id=event.run_id,
        correlation_id=event.correlation_id,
        type=event.type,
        actor=event.actor,
        payload=event.payload,
        artifact_hash=event.artifact_hash,
        idempotency_key=idempotency_key or None,
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if idempotency_key:
            existing = _find_idempotent(db, company_id, project_id, idempotency_key)
            if existing is not None:
                return existing
        raise
    db.refresh(record)
    return record


def list_events(
    db: Session,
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
    return list(db.execute(statement).scalars())


def _all_events(
    db: Session,
    *,
    company_id: str,
    project_id: str,
    run_id: str | None = None,
) -> list[EventRecord]:
    rows: list[EventRecord] = []
    after_seq = 0
    while True:
        batch = list_events(
            db,
            company_id=company_id,
            project_id=project_id,
            run_id=run_id,
            after_seq=after_seq,
            limit=PAGE_SIZE,
        )
        if not batch:
            break
        rows.extend(batch)
        after_seq = batch[-1].seq
        if len(batch) < PAGE_SIZE:
            break
    return rows


def replay_events(
    db: Session,
    *,
    company_id: str,
    project_id: str,
    run_id: str | None = None,
) -> list[Event]:
    return [
        record_to_contract(record)
        for record in _all_events(
            db, company_id=company_id, project_id=project_id, run_id=run_id
        )
    ]


def build_evidence_pack(
    db: Session,
    *,
    company_id: str,
    project_id: str,
    run_id: str,
) -> EvidencePack:
    records = _all_events(
        db, company_id=company_id, project_id=project_id, run_id=run_id
    )
    events = [record_to_contract(record) for record in records]
    artifacts: list[dict] = []
    hashes: dict[str, str] = {}
    verdict: ReviewVerdict | None = None
    for record in records:
        payload = record.payload or {}
        artifact = payload.get("artifact")
        if isinstance(artifact, dict):
            artifacts.append(artifact)
            path = artifact.get("path")
            if isinstance(path, str) and path:
                hash_value = artifact.get("hash")
                hashes[path] = hash_value if isinstance(hash_value, str) else ""
        raw_verdict = payload.get("verdict")
        if isinstance(raw_verdict, dict):
            try:
                validated = ReviewVerdict.model_validate(raw_verdict)
            except ValueError:
                continue
            verdict = validated

    return EvidencePack(
        run_id=run_id,
        project_id=project_id,
        events=events,
        artifacts=artifacts,
        verdict=verdict,
        hashes=hashes,
    )
