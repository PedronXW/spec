"""Rotas de projetos."""


from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUserDep, DbSessionDep
from app.api.routes.errors import raise_rbac_error
from app.api.schemas import (
    AddProjectMemberRequest,
    ProjectConfigOut,
    ProjectConfigUpdate,
    ProjectCreate,
    ProjectMemberListOut,
    ProjectMemberOut,
    ProjectOut,
    ScanResultOut,
)
from app.domain.capabilities import InvalidCapabilitiesError
from app.projects.scanner import ScanError
from app.services.errors import DuplicateMembershipError
from app.services.project import (
    InvalidReviewSlugsError,
    RepoCreationError,
    add_project_member,
    create_project,
    delete_project,
    get_project,
    get_project_config,
    list_project_members,
    list_projects,
    scan_project,
    update_project_config,
)
from app.services.rbac import NotFound, PermissionDenied

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectOut)
def create(
    payload: ProjectCreate,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return create_project(
            db,
            current,
            payload.name,
            payload.type.value,
            repo_url=payload.repo_url,
            create_repo=payload.create_repo.model_dump() if payload.create_repo else None,
            organization_id=current.organization_id,
            workspace_id=current.workspace_id,
        )
    except PermissionDenied as e:
        raise_rbac_error(e)
    except RepoCreationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None


@router.get("", response_model=list[ProjectOut])
def list_all(
    current: CurrentUserDep,
    db: DbSessionDep,
) -> list[dict]:
    try:
        return list_projects(db, current)
    except PermissionDenied as e:
        raise_rbac_error(e)


@router.get("/{project_id}", response_model=ProjectOut)
def get_one(
    project_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return get_project(db, current, project_id)
    except NotFound as e:
        raise_rbac_error(e)


@router.delete("/{project_id}")
def remove(
    project_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> Response:
    try:
        delete_project(db, current, project_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/members", response_model=ProjectMemberOut)
def add_member(
    project_id: str,
    payload: AddProjectMemberRequest,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return add_project_member(
            db, current, project_id, payload.email, payload.role.value
        )
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except DuplicateMembershipError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="usuário já é membro do projeto") from None


@router.post("/{project_id}/scan", response_model=ScanResultOut)
def scan(
    project_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return scan_project(db, current, project_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except ScanError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None


@router.get("/{project_id}/config", response_model=ProjectConfigOut)
def get_config(
    project_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return get_project_config(db, current, project_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.put("/{project_id}/config", response_model=ProjectConfigOut)
def put_config(
    project_id: str,
    payload: ProjectConfigUpdate,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return update_project_config(
            db,
            current,
            project_id,
            review_slugs=payload.review_slugs,
            merge_policy=payload.merge_policy,
            require_spec_approval=payload.require_spec_approval,
            artifact_language=payload.artifact_language,
            capabilities=payload.capabilities,
            types=payload.types,
            repo_private=payload.repo_private,
            repo_name=payload.repo_name,
            repo_description=payload.repo_description,
        )
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except InvalidCapabilitiesError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
        ) from None
    except InvalidReviewSlugsError:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="review_slugs contém slug de revisão desconhecido ou de outra empresa",
        ) from None


@router.get("/{project_id}/members", response_model=list[ProjectMemberListOut])
def list_members(
    project_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> list[dict]:
    try:
        return list_project_members(db, current, project_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)