"""Rotas de demandas."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep
from app.api.routes.errors import raise_rbac_error
from app.api.schemas import DemandCreate, DemandDetailOut, DemandOut, JobOut
from app.services.demand import (
    create_demand,
    get_demand,
    list_demands,
    start_demand,
)
from app.services.preview import PreviewNotAllowed, start_preview, stop_preview
from app.services.rbac import NotFound, PermissionDenied

router = APIRouter(prefix="/demands", tags=["demands"])


@router.post("", response_model=DemandOut)
def create(payload: DemandCreate, current: CurrentUserDep) -> dict:
    try:
        return create_demand(current.user, payload.project_id, payload.title, payload.description)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.get("", response_model=list[DemandOut])
def list_all(project_id: str, current: CurrentUserDep) -> list[dict]:
    try:
        return list_demands(current.user, project_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.get("/{demand_id}", response_model=DemandDetailOut)
def get_one(demand_id: str, current: CurrentUserDep) -> dict:
    try:
        return get_demand(current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.post("/{demand_id}/start", response_model=JobOut)
def start(demand_id: str, current: CurrentUserDep) -> dict:
    try:
        return start_demand(current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.post("/{demand_id}/preview/start")
def preview_start(demand_id: str, current: CurrentUserDep) -> dict:
    try:
        return start_preview(current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except PreviewNotAllowed as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None


@router.post("/{demand_id}/preview/stop")
def preview_stop(demand_id: str, current: CurrentUserDep) -> dict:
    try:
        return stop_preview(current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except PreviewNotAllowed as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None