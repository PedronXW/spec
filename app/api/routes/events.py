"""Rotas do Merovingian: eventos e evidence pack."""

from fastapi import APIRouter

from app.api.deps import CurrentUserDep, DbSessionDep
from app.api.schemas import EventCreate, EventOut
from app.domain.contracts import EvidencePack
from app.services import event as event_service

router = APIRouter(tags=["events"])


def _out(record) -> EventOut:
    return EventOut(
        seq=record.seq,
        id=record.id,
        project_id=record.project_id,
        run_id=record.run_id,
        correlation_id=record.correlation_id,
        type=record.type,
        actor=record.actor,
        payload=record.payload or {},
        artifact_hash=record.artifact_hash,
        created_at=record.created_at.isoformat() if record.created_at else "",
    )


@router.post("/events", response_model=EventOut)
def append_event(
    payload: EventCreate,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> EventOut:
    return _out(event_service.append(db, current, payload))


@router.get("/projects/{project_id}/events", response_model=list[EventOut])
def list_events(
    project_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
    run_id: str | None = None,
    correlation_id: str | None = None,
    after_seq: int = 0,
    limit: int = 100,
) -> list[EventOut]:
    records = event_service.list_events(
        db,
        current,
        project_id,
        run_id=run_id,
        correlation_id=correlation_id,
        after_seq=after_seq,
        limit=limit,
    )
    return [_out(record) for record in records]


@router.get(
    "/projects/{project_id}/runs/{run_id}/evidence", response_model=EvidencePack
)
def run_evidence(
    project_id: str,
    run_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> EvidencePack:
    return event_service.evidence(db, current, project_id, run_id)
