"""Rotas de company (membros + empresa)."""


from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep
from app.api.routes.errors import raise_rbac_error
from app.api.schemas import (
    AddCompanyMemberRequest,
    CompanyOut,
    CompanyUpdate,
    MemberRoleUpdate,
    UserOut,
)
from app.services.auth import DuplicateEmailError
from app.services.company import (
    CompanyRuleError,
    add_company_member,
    get_company,
    list_company_members,
    remove_member,
    update_company,
    update_member_role,
)
from app.services.rbac import NotFound, PermissionDenied

router = APIRouter(prefix="/company", tags=["company"])


@router.get("", response_model=CompanyOut)
def get_info(current: CurrentUserDep) -> dict:
    try:
        return get_company(current.user)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.put("", response_model=CompanyOut)
def update_info(payload: CompanyUpdate, current: CurrentUserDep) -> dict:
    try:
        return update_company(current.user, payload.name)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)


@router.post("/members", response_model=UserOut)
def add_member(
    payload: AddCompanyMemberRequest,
    current: CurrentUserDep,
) -> dict:
    try:
        return add_company_member(
            current.user,
            payload.email,
            payload.password,
            payload.company_role.value,
        )
    except PermissionDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente") from None
    except DuplicateEmailError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email já cadastrado") from None


@router.get("/members", response_model=list[UserOut])
def list_members(current: CurrentUserDep) -> list[dict]:
    try:
        return list_company_members(current.user)
    except PermissionDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente") from None


@router.put("/members/{user_id}/role", response_model=UserOut)
def change_role(
    user_id: str,
    payload: MemberRoleUpdate,
    current: CurrentUserDep,
) -> dict:
    try:
        return update_member_role(current.user, user_id, payload.company_role.value)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except CompanyRuleError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None


@router.delete("/members/{user_id}", response_model=UserOut)
def remove(user_id: str, current: CurrentUserDep) -> dict:
    try:
        return remove_member(current.user, user_id)
    except (PermissionDenied, NotFound) as e:
        raise_rbac_error(e)
    except CompanyRuleError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None
