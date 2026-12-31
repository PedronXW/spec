"""Caso de uso de entrega: Oracle → Morpheus → Smith → Neo com evidência."""

import hashlib
import tempfile
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.api.schemas import DeliveryRequest, DeliveryResponse
from app.domain.contracts import Event
from app.pipeline.state import PipelineState
from app.services import event_store as events_service
from app.services.delivery_agents.neo import NeoError
from app.services.delivery_agents.orchestrator import OrchestratorError, run_delivery
from app.services.rbac import require_project_access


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
    events_service.append_event(
        db, company_id=tenant, project_id=project_id, event=event
    )


def deliver(
    db: Session,
    actor,
    project_id: str,
    payload: DeliveryRequest,
    tmp_root: Path | None = None,
) -> DeliveryResponse:
    project = require_project_access(db, project_id, actor)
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
        if tmp_root is None:
            with tempfile.TemporaryDirectory(prefix="dp-delivery-") as tmp:
                result = run_delivery(state, Path(tmp))
        else:
            result = run_delivery(state, tmp_root)
    except (OrchestratorError, NeoError) as exc:
        raise ValueError(str(exc)) from None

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
