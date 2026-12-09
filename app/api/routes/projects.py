"""Rotas de projetos."""

from typing import NoReturn

from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUserDep
from app.api.schemas import (
    AddProjectMemberRequest,
    ProjectConfigOut,
    ProjectConfigUpdate,
    ProjectCreate,
    ProjectMemberOut,
    ProjectOut,
    ScanResultOut,
)
from app.projects.scanner import ScanError
from app.services.errors import DuplicateMembershipError
from app.services.project import (
    add_project_member,
    create_project,
    delete_project,
    get_project,
    get_project_config,
    list_projects,
    scan_project,
    update_project_config,
)
from app.services.rbac import NotFound, PermissionDenied

router = APIRouter(prefix="/projects", tags=["projects"])


def _handle_rbac_errors(e: Exception) -> HTTPException:
    if isinstance(e, PermissionDenied):
        return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente")
    if isinstance(e, NotFound):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="não encontrado")
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


def _raise_rbac_error(e: Exception) -> NoReturn:
    raise _handle_rbac_errors(e) from None


@router.post("", response_model=ProjectOut)
def create(
    payload: ProjectCreate,
    current: CurrentUserDep,
) -> dict:
    try:
        return create_project(current.user, payload.name, payload.repo_url, payload.type.value)
    except PermissionDenied as e:
        _raise_rbac_error(e)


@router.get("", response_model=list[ProjectOut])
def list_all(current: CurrentUserDep) -> list[dict]:
    try:
        return list_projects(current.user)
    except PermissionDenied as e:
        _raise_rbac_error(e)


@router.get("/{project_id}", response_model=ProjectOut)
def get_one(project_id: str, current: CurrentUserDep) -> dict:
    try:
        return get_project(current.user, project_id)
    except NotFound as e:
        _raise_rbac_error(e)


@router.delete("/{project_id}")
def remove(project_id: str, current: CurrentUserDep) -> Response:
    try:
        delete_project(current.user, project_id)
    except (PermissionDenied, NotFound) as e:
        _raise_rbac_error(e)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{project_id}/members", response_model=ProjectMemberOut)
def add_member(
    project_id: str,
    payload: AddProjectMemberRequest,
    current: CurrentUserDep,
) -> dict:
    try:
        return add_project_member(
            current.user, project_id, payload.email, payload.role.value
        )
    except (PermissionDenied, NotFound) as e:
        _raise_rbac_error(e)
    except DuplicateMembershipError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="usuário já é membro do projeto") from None


@router.post("/{project_id}/scan", response_model=ScanResultOut)
def scan(project_id: str, current: CurrentUserDep) -> dict:
    try:
        return scan_project(current.user, project_id)
    except (PermissionDenied, NotFound) as e:
        _raise_rbac_error(e)
    except ScanError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None


@router.get("/{project_id}/config", response_model=ProjectConfigOut)
def get_config(project_id: str, current: CurrentUserDep) -> dict:
    try:
        return get_project_config(current.user, project_id)
    except (PermissionDenied, NotFound) as e:
        _raise_rbac_error(e)


@router.put("/{project_id}/config", response_model=ProjectConfigOut)
def put_config(
    project_id: str,
    payload: ProjectConfigUpdate,
    current: CurrentUserDep,
) -> dict:
    try:
        return update_project_config(
            current.user,
            project_id,
            process_spec=payload.process_spec,
            merge_policy=payload.merge_policy,
            battery_level=payload.battery_level,
            types=payload.types,
        )
    except (PermissionDenied, NotFound) as e:
        _raise_rbac_error(e)