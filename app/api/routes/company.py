"""Rotas de company (membros)."""


from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep
from app.api.schemas import AddCompanyMemberRequest, UserOut
from app.services.auth import DuplicateEmailError
from app.services.company import add_company_member, list_company_members
from app.services.rbac import PermissionDenied

router = APIRouter(prefix="/company", tags=["company"])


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
    except PermissionDenied as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e) or "permissão insuficiente") from None
    except DuplicateEmailError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email já cadastrado") from None


@router.get("/members", response_model=list[UserOut])
def list_members(current: CurrentUserDep) -> list[dict]:
    try:
        return list_company_members(current.user)
    except PermissionDenied as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e) or "permissão insuficiente") from None