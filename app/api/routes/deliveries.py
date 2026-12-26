"""Rotas de entrega: Oracle -> Morpheus -> Smith -> Neo com evidência."""

import hashlib
import tempfile
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import CurrentUserDep
from app.api.schemas import DeliveryRequest, DeliveryResponse
from app.contracts import Event
from app.db.models import Project
from app.db.session import get_db
from app.events import service
from app.pipeline.state import PipelineState
from app.repositories.project import ProjectRepository
from app.roles.neo import NeoError
from app.roles.orchestrator import OrchestratorError, run_delivery

router = APIRouter(tags=["deliveries"])


def _project(db: Session, current: CurrentUserDep, project_id: str) -> Project:
    project = db.get(Project, project_id)
    tenant = (project.organization_id or project.company_id) if project else None
    if project is None or tenant != (current.organization_id or current.company_id):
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


def _emit(
    db: Session,
    *,
    tenant: str,
    project_id: str,
    run_id: str,
    kind: str,
    payload: dict,
) -> None:
    event = Event(
        type=kind,
        actor="orchestrator",
        tenant_id=tenant,
        project_id=project_id,
        run_id=run_id,
        payload=payload,
    )
    service.append_event(
        db, company_id=tenant, project_id=project_id, event=event
    )


@router.post("/projects/{project_id}/deliveries", response_model=DeliveryResponse)
def deliver(
    project_id: str,
    payload: DeliveryRequest,
    current: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> DeliveryResponse:
    project = _project(db, current, project_id)
    tenant = project.organization_id or project.company_id
    run_id = uuid.uuid4().hex

    state = PipelineState(
        demand_id=run_id,
        project_id=project.id,
        company_id=tenant,
        title=payload.summary,
        description=payload.summary,
        plan=payload.summary,
        acceptance_criteria=payload.acceptance_criteria,
        spec={"contract": payload.contract, "test_plan": payload.test_plan},
        target_files=payload.target_files,
        implementation={"files": payload.implementation},
        knowledge={"capabilities": {}, "artifact_language": "en"},
    )

    _emit(
        db,
        tenant=tenant,
        project_id=project.id,
        run_id=run_id,
        kind="delivery.started",
        payload={"summary": payload.summary},
    )

    try:
        with tempfile.TemporaryDirectory(prefix="dp-delivery-") as tmp:
            result = run_delivery(state, Path(tmp))
    except (OrchestratorError, NeoError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from None

    _emit(
        db,
        tenant=tenant,
        project_id=project.id,
        run_id=run_id,
        kind="oracle.spec.produced",
        payload=result.expectation.model_dump(),
    )
    _emit(
        db,
        tenant=tenant,
        project_id=project.id,
        run_id=run_id,
        kind="morpheus.plan.ready",
        payload=result.plan.model_dump(),
    )
    _emit(
        db,
        tenant=tenant,
        project_id=project.id,
        run_id=run_id,
        kind="smith.verdict",
        payload=result.verdict.model_dump(),
    )

    delivery_status = (
        "approved_for_dev_review"
        if result.verdict.status == "approved"
        else result.verdict.status
    )
    if delivery_status == "approved_for_dev_review":
        artifacts = {
            str(item.get("path")): str(item.get("content", ""))
            for item in payload.implementation
        }
        for path in result.applied:
            _emit(
                db,
                tenant=tenant,
                project_id=project.id,
                run_id=run_id,
                kind="neo.applied",
                payload={
                    "artifact": {
                        "path": path,
                        "hash": hashlib.sha256(
                            artifacts.get(path, "").encode("utf-8")
                        ).hexdigest(),
                    }
                },
            )
        _emit(
            db,
            tenant=tenant,
            project_id=project.id,
            run_id=run_id,
            kind="delivery.completed",
            payload={"applied": result.applied},
        )
    else:
        _emit(
            db,
            tenant=tenant,
            project_id=project.id,
            run_id=run_id,
            kind="delivery.blocked",
            payload={
                "status": delivery_status,
                "findings": [f.model_dump() for f in result.verdict.findings],
            },
        )

    return DeliveryResponse(
        run_id=run_id,
        status=delivery_status,
        expectation=result.expectation.model_dump(),
        plan=result.plan.model_dump(),
        verdict=result.verdict.model_dump(),
        applied=result.applied,
    )
