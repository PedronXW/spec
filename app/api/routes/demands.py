"""Rotas de demandas."""


from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep, DbSessionDep
from app.api.routes.errors import raise_rbac_error
from app.api.schemas import (
    DemandCreate,
    DemandDetailOut,
    DemandOut,
    JobOut,
    RejectReviewRequest,
)
from app.services.demand import (
    DependencyBlocked,
    SpecApprovalError,
    approve_spec,
    create_demand,
    get_demand,
    list_demands,
    start_demand,
)
from app.services.preview import PreviewNotAllowed, start_preview, stop_preview
from app.services.rbac import NotFound, PermissionDenied
from app.services.review import ReviewStateError, approve_review, reject_review, start_review

router = APIRouter(prefix="/demands", tags=["demands"])


@router.post("", response_model=DemandOut)
def create(
    payload: DemandCreate,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return create_demand(
            db,
            current.user,
            payload.project_id,
            payload.title,
            payload.description,
            payload.target_files,
            payload.kind,
            payload.depends_on,
        )
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except DependencyBlocked as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None


@router.get("", response_model=list[DemandOut])
def list_all(
    project_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> list[dict]:
    try:
        return list_demands(db, current.user, project_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.get("/{demand_id}", response_model=DemandDetailOut)
def get_one(
    demand_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return get_demand(db, current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.post("/{demand_id}/start", response_model=JobOut)
def start(
    demand_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return start_demand(db, current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except DependencyBlocked as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None


@router.post("/{demand_id}/spec/approve", response_model=JobOut)
def spec_approve(
    demand_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return approve_spec(db, current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except SpecApprovalError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None


@router.post("/{demand_id}/preview/start")
def preview_start(
    demand_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return start_preview(db, current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except PreviewNotAllowed as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None


@router.post("/{demand_id}/preview/stop")
def preview_stop(
    demand_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return stop_preview(db, current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except PreviewNotAllowed as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None

@router.post("/{demand_id}/review/start")
def review_start(
    demand_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return start_review(db, current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except ReviewStateError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None


@router.post("/{demand_id}/review/approve")
def review_approve(
    demand_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return approve_review(db, current.user, demand_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except ReviewStateError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None


@router.post("/{demand_id}/review/reject")
def review_reject(
    demand_id: str,
    payload: RejectReviewRequest,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return reject_review(db, current.user, demand_id, payload.feedback)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except ReviewStateError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e)) from None
