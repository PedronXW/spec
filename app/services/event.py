"""Casos de uso do event store/evidence."""

from sqlalchemy.orm import Session

from app.api.schemas import EventCreate
from app.db.models import EventRecord
from app.domain.contracts import Event, EvidencePack
from app.services import event_store as service
from app.services.rbac import require_project_access


def _tenant(project) -> str:
    return project.organization_id or project.company_id


def append(db: Session, actor, payload: EventCreate) -> EventRecord:
    project = require_project_access(db, payload.project_id, actor)
    tenant_id = _tenant(project)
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
    return service.append_event(
        db,
        company_id=tenant_id,
        project_id=project.id,
        event=event,
        idempotency_key=payload.idempotency_key,
    )


def list_events(
    db: Session,
    actor,
    project_id: str,
    *,
    run_id: str | None = None,
    correlation_id: str | None = None,
    after_seq: int = 0,
    limit: int = 100,
) -> list[EventRecord]:
    project = require_project_access(db, project_id, actor)
    return service.list_events(
        db,
        company_id=_tenant(project),
        project_id=project.id,
        run_id=run_id,
        correlation_id=correlation_id,
        after_seq=after_seq,
        limit=min(max(limit, 1), 500),
    )


def evidence(
    db: Session, actor, project_id: str, run_id: str
) -> EvidencePack:
    project = require_project_access(db, project_id, actor)
    return service.build_evidence_pack(
        db,
        company_id=_tenant(project),
        project_id=project.id,
        run_id=run_id,
    )
