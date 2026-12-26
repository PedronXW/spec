"""Rotas de API tokens (org/projeto/usuário)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import ApiTokenPrincipalDep, CurrentUserDep
from app.api.schemas import (
    ApiTokenCreate,
    ApiTokenCreated,
    ApiTokenOut,
    ApiTokenWhoami,
)
from app.db.models import ApiToken, Project
from app.db.session import get_db
from app.repositories.project import ProjectRepository
from app.tokens.service import TokenError, create_token, revoke_token

router = APIRouter(prefix="/tokens", tags=["tokens"])


def _authorize_create(
    db: Session, current: CurrentUserDep, payload: ApiTokenCreate
) -> tuple[str, str | None]:
    if payload.owner_type == "user":
        if payload.owner_id != current.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente"
            )
        return current.organization_id, current.workspace_id

    if payload.owner_type == "org":
        if payload.owner_id != current.organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente"
            )
        if current.company_role not in {"owner", "admin"}:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente"
            )
        return current.organization_id, current.workspace_id

    if payload.owner_type == "project":
        project = db.get(Project, payload.owner_id)
        tenant = (
            (project.organization_id or project.company_id) if project else None
        )
        if project is None or tenant != current.organization_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="projeto não encontrado"
            )
        if current.company_role not in {"owner", "admin"}:
            membership = ProjectRepository(db).get_membership(project.id, current.id)
            if membership is None or membership.role not in {"owner", "admin"}:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="permissão insuficiente",
                )
        return current.organization_id, project.workspace_id

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST, detail="owner_type inválido"
    )


@router.post("", response_model=ApiTokenCreated)
def create(
    payload: ApiTokenCreate,
    current: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> ApiTokenCreated:
    company_id, workspace_id = _authorize_create(db, current, payload)
    try:
        record, plaintext = create_token(
            db,
            company_id=company_id,
            workspace_id=workspace_id,
            owner_type=payload.owner_type,
            owner_id=payload.owner_id,
            scopes=payload.scopes,
            name=payload.name,
            expires_in_days=payload.expires_in_days,
        )
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from None
    data = ApiTokenOut.model_validate(record).model_dump()
    return ApiTokenCreated(**data, token=plaintext)


@router.get("", response_model=list[ApiTokenOut])
def list_tokens(
    current: CurrentUserDep,
    db: Annotated[Session, Depends(get_db)],
) -> list[ApiToken]:
    statement = select(ApiToken).where(ApiToken.company_id == current.organization_id)
    if current.company_role not in {"owner", "admin"}:
        statement = statement.where(
            ApiToken.owner_type == "user", ApiToken.owner_id == current.id
        )
    rows = db.execute(statement.order_by(ApiToken.created_at)).scalars().all()
    return list(rows)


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
    db: Annotated[Session, Depends(get_db)],
) -> dict:
    record = db.get(ApiToken, token_id)
    if record is None or record.company_id != current.organization_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="token não encontrado"
        )
    allowed = current.company_role in {"owner", "admin"} or (
        record.owner_type == "user" and record.owner_id == current.id
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente"
        )
    revoke_token(db, record)
    return {"status": "revoked"}
