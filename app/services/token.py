"""Casos de uso de API tokens."""

from sqlalchemy.orm import Session

from app.api.schemas import ApiTokenCreate
from app.db.models import ApiToken
from app.repositories.project import ProjectRepository
from app.repositories.token import TokenRepository
from app.services.token_store import create_token, revoke_token


class TokenAccessError(Exception):
    pass


def _authorize_create(
    db: Session, current, payload: ApiTokenCreate
) -> tuple[str, str | None]:
    if payload.owner_type == "user":
        if payload.owner_id != current.id:
            raise TokenAccessError("permissão insuficiente")
        return current.organization_id, current.workspace_id
    if payload.owner_type == "org":
        if payload.owner_id != current.organization_id:
            raise TokenAccessError("permissão insuficiente")
        if current.company_role not in {"owner", "admin"}:
            raise TokenAccessError("permissão insuficiente")
        return current.organization_id, current.workspace_id
    if payload.owner_type == "project":
        project = ProjectRepository(db).get_by_id(payload.owner_id)
        tenant = (project.organization_id or project.company_id) if project else None
        if project is None or tenant != current.organization_id:
            raise LookupError("projeto não encontrado")
        if current.company_role not in {"owner", "admin"}:
            membership = ProjectRepository(db).get_membership(project.id, current.id)
            if membership is None or membership.role not in {"owner", "admin"}:
                raise TokenAccessError("permissão insuficiente")
        return current.organization_id, project.workspace_id
    raise TokenAccessError("owner_type inválido")


def create(db: Session, current, payload: ApiTokenCreate) -> tuple[ApiToken, str]:
    company_id, workspace_id = _authorize_create(db, current, payload)
    return create_token(
        db,
        company_id=company_id,
        workspace_id=workspace_id,
        owner_type=payload.owner_type,
        owner_id=payload.owner_id,
        scopes=payload.scopes,
        name=payload.name,
        expires_in_days=payload.expires_in_days,
    )


def list_for_current(db: Session, current) -> list[ApiToken]:
    return TokenRepository(db).list_for_company(
        current.organization_id,
        current.id,
        current.company_role in {"owner", "admin"},
    )


def revoke(db: Session, current, token_id: str) -> None:
    record = TokenRepository(db).get(token_id)
    if record is None or record.company_id != current.organization_id:
        raise LookupError("token não encontrado")
    allowed = current.company_role in {"owner", "admin"} or (
        record.owner_type == "user" and record.owner_id == current.id
    )
    if not allowed:
        raise TokenAccessError("permissão insuficiente")
    revoke_token(db, record)
