"""Rotas SCIM 2.0 (Users)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import ApiTokenPrincipalDep
from app.db.session import get_db
from app.scim.service import ScimError, create_user, deactivate_user, list_users, to_scim

router = APIRouter(prefix="/scim/v2", tags=["scim"])


def _require(principal: ApiTokenPrincipalDep) -> ApiTokenPrincipalDep:
    if principal.owner_type != "org":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="token de org requerido"
        )
    if "admin" not in principal.scopes and "scim:users" not in principal.scopes:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="escopo scim:users requerido"
        )
    return principal


@router.get("/Users")
def list_scim_users(
    principal: ApiTokenPrincipalDep,
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    _require(principal)
    users = list_users(db, principal.organization_id)
    return {
        "schemas": ["urn:ietf:params:scim:api:messages:2.0:ListResponse"],
        "totalResults": len(users),
        "Resources": [to_scim(user) for user in users],
    }


@router.post("/Users", status_code=status.HTTP_201_CREATED)
def create_scim_user(
    payload: dict,
    principal: ApiTokenPrincipalDep,
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    _require(principal)
    try:
        user = create_user(db, principal.organization_id, payload)
    except ScimError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from None
    return to_scim(user)


@router.delete("/Users/{user_id}")
def deactivate_scim_user(
    user_id: str,
    principal: ApiTokenPrincipalDep,
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    _require(principal)
    try:
        user = deactivate_user(db, principal.organization_id, user_id)
    except ScimError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None
    return to_scim(user, active=False)
