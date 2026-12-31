"""Rotas de API tokens (org/projeto/usuário)."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import ApiTokenPrincipalDep, CurrentUserDep, DbSessionDep
from app.api.schemas import (
    ApiTokenCreate,
    ApiTokenCreated,
    ApiTokenOut,
    ApiTokenWhoami,
)
from app.services import token as token_service
from app.services.token import TokenAccessError
from app.services.token_store import TokenError

router = APIRouter(prefix="/tokens", tags=["tokens"])


@router.post("", response_model=ApiTokenCreated)
def create(
    payload: ApiTokenCreate,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> ApiTokenCreated:
    try:
        record, plaintext = token_service.create(db, current, payload)
    except TokenAccessError as exc:
        detail = str(exc)
        code = (
            status.HTTP_400_BAD_REQUEST
            if detail == "owner_type inválido"
            else status.HTTP_403_FORBIDDEN
        )
        raise HTTPException(status_code=code, detail=detail) from None
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from None
    data = ApiTokenOut.model_validate(record).model_dump()
    return ApiTokenCreated(**data, token=plaintext)


@router.get("", response_model=list[ApiTokenOut])
def list_tokens(
    current: CurrentUserDep,
    db: DbSessionDep,
) -> list[ApiTokenOut]:
    return token_service.list_for_current(db, current)


@router.get("/whoami", response_model=ApiTokenWhoami)
def whoami(principal: ApiTokenPrincipalDep) -> ApiTokenWhoami:
    return ApiTokenWhoami(
        token_id=principal.token_id,
        owner_type=principal.owner_type,
        owner_id=principal.owner_id,
        organization_id=principal.organization_id,
        workspace_id=principal.workspace_id,
        scopes=principal.scopes,
    )


@router.delete("/{token_id}")
def revoke(
    token_id: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        token_service.revoke(db, current, token_id)
    except TokenAccessError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)
        ) from None
    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)
        ) from None
    return {"status": "revoked"}
