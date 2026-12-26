"""Rotas do Merovingian: eventos e evidence pack."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep
from app.api.schemas import EventCreate, EventOut
from app.contracts import Event, EvidencePack
from app.db.models import EventRecord, Project
from app.db.session import get_db
from app.events import service
from app.repositories.project import ProjectRepository

router = APIRouter(tags=["events"])


def _project(db: Session, current: CurrentUserDep, project_id: str) -> Project:
    project = db.get(Project, project_id)
    tenant_id = project.organization_id or project.company_id if project else None
    if project is None or tenant_id != (current.organization_id or current.company_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="projeto não encontrado"
        )
    if current.company_role not in {"owner", "admin"}:
        membership = ProjectRepository(db).get_membership(project.id, current.id)
        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="projeto não encontrado",
            )
    return project


def _out(record: EventRecord) -> EventOut:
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
    db: Annotated[Session, Depends(get_db)],
) -> EventOut:
    project = _project(db, current, payload.project_id)
    tenant_id = project.organization_id or project.company_id
    event = Event(
        type=payload.type,
        actor=payload.actor,
        tenant_id=tenant_id,
        project_id=project.id,
        run_id=payload.run_id,
        correlation_id=payload.correlation_id,
        payload=payload.payload,
        artifact_hash=payload.artifact_hash,
    )
    record = service.append_event(
        db,
        company_id=tenant_id,
        project_id=project.id,
        event=event,
        idempotency_key=payload.idempotency_key,
    )
    return _out(record)


@router.get("/projects/{project_id}/events", response_model=list[EventOut])
def list_events(
    project_id: str,
    current: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
    run_id: str | None = None,
    correlation_id: str | None = None,
    after_seq: int = 0,
    limit: int = 100,
) -> list[EventOut]:
    project = _project(db, current, project_id)
    records = service.list_events(
        db,
        company_id=project.organization_id or project.company_id,
        project_id=project.id,
        run_id=run_id,
        correlation_id=correlation_id,
        after_seq=after_seq,
        limit=min(max(limit, 1), 500),
    )
    return [_out(record) for record in records]


@router.get(
    "/projects/{project_id}/runs/{run_id}/evidence", response_model=EvidencePack
)
def run_evidence(
    project_id: str,
    run_id: str,
    current: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> EvidencePack:
    project = _project(db, current, project_id)
    return service.build_evidence_pack(
        db,
        company_id=project.organization_id or project.company_id,
        project_id=project.id,
        run_id=run_id,
    )
