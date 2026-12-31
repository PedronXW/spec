"""Dependências FastAPI: CurrentUser e guards RBAC."""

from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db.models import (
    OrganizationMembership,
    User,
    Workspace,
    WorkspaceMembership,
)
from app.db.session import get_db
from app.repositories.external.auth import (
    AuthProviderError,
    resolve_supabase_user,
    verify_supabase_token,
)
from app.repositories.user import UserRepository
from app.services.token_store import TokenError, verify_token

bearer = HTTPBearer(auto_error=False)


@dataclass
class ApiTokenPrincipal:
    token_id: str
    owner_type: str
    owner_id: str
    organization_id: str
    workspace_id: str | None
    scopes: list[str]


class CurrentUser:
    """Usuário autenticado + organização/workspace ativos."""

    def __init__(
        self,
        user: User,
        settings: Settings,
        *,
        organization_id: str | None,
        workspace_id: str | None,
        organization_role: str | None,
        workspace_role: str | None,
    ) -> None:
        self.user = user
        self.settings = settings
        self.organization_id = organization_id
        self.workspace_id = workspace_id
        self.organization_role = organization_role
        self.workspace_role = workspace_role

    @property
    def id(self) -> str:
        return self.user.id

    @property
    def email(self) -> str:
        return self.user.email

    @property
    def company_id(self) -> str | None:
        return self.organization_id

    @property
    def company_role(self) -> str:
        return self.organization_role or self.user.company_role


def _decode_token(token: str, settings: Settings) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def _membership(db: Session, user_id: str, organization_id: str | None):
    if organization_id is None:
        return None
    return db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.organization_id == organization_id,
        )
    )


def _deny(detail: str) -> None:
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def _resolve_context(
    db: Session,
    user: User,
    payload: dict,
    x_org_id: str | None,
    x_workspace_id: str | None,
) -> dict:
    organization_id = x_org_id or payload.get("organization_id")
    workspace_id = x_workspace_id or payload.get("workspace_id")

    workspace = None
    if workspace_id is not None:
        workspace = db.get(Workspace, workspace_id)
        if workspace is None:
            _deny("workspace inválido")
        if organization_id is not None and workspace.organization_id != organization_id:
            _deny("workspace fora da organização")
        if organization_id is None:
            organization_id = workspace.organization_id

    if organization_id is None:
        first = db.scalar(
            select(OrganizationMembership)
            .where(OrganizationMembership.user_id == user.id)
            .order_by(OrganizationMembership.created_at)
        )
        if first is not None:
            organization_id = first.organization_id

    if organization_id is None:
        return {
            "organization_id": None,
            "workspace_id": None,
            "organization_role": user.company_role,
            "workspace_role": None,
        }

    membership = _membership(db, user.id, organization_id)
    if membership is None:
        _deny("organização sem acesso")

    workspace_membership = _workspace_membership(
        db, user.id, organization_id, workspace_id
    )
    if workspace_id is not None and workspace_membership is None:
        _deny("workspace sem acesso")

    if workspace_id is None:
        workspace_membership = _workspace_membership(
            db, user.id, organization_id, None
        )
        if workspace_membership is not None:
            workspace_id = workspace_membership.workspace_id

    return {
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "organization_role": membership.role,
        "workspace_role": workspace_membership.role
        if workspace_membership is not None
        else None,
    }


def _workspace_membership(
    db: Session,
    user_id: str,
    organization_id: str,
    workspace_id: str | None,
) -> WorkspaceMembership | None:
    statement = (
        select(WorkspaceMembership)
        .join(Workspace, Workspace.id == WorkspaceMembership.workspace_id)
        .where(
            WorkspaceMembership.user_id == user_id,
            Workspace.organization_id == organization_id,
        )
        .order_by(WorkspaceMembership.created_at)
    )
    if workspace_id is not None:
        statement = statement.where(WorkspaceMembership.workspace_id == workspace_id)
    return db.scalar(statement)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    x_org_id: Annotated[str | None, Header(alias="X-Org-Id")] = None,
    x_workspace_id: Annotated[str | None, Header(alias="X-Workspace-Id")] = None,
) -> CurrentUser:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="autenticação requerida"
        )

    if credentials.credentials.startswith("dp_"):
        try:
            token = verify_token(db, credentials.credentials)
        except TokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
            ) from None
        if token.owner_type != "user":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="token de API não é de usuário",
            )
        user = db.get(User, token.owner_id)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="usuário não encontrado",
            )
        payload = {
            "organization_id": token.company_id,
            "workspace_id": token.workspace_id,
        }
        context = _resolve_context(db, user, payload, x_org_id, x_workspace_id)
        return CurrentUser(user, settings, **context)

    payload: dict = {}
    if settings.auth_provider == "supabase":
        try:
            identity = verify_supabase_token(credentials.credentials, settings)
            user = resolve_supabase_user(db, identity)
        except AuthProviderError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
            ) from None
    else:
        try:
            payload = _decode_token(credentials.credentials, settings)
            if payload.get("type") != "access":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido"
                )
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="token expirado"
            ) from None
        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido"
            ) from None

        sub = payload.get("sub")
        if not isinstance(sub, str):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido"
            )
        user = UserRepository(db).get_by_id(sub)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="usuário não encontrado",
            )

    context = _resolve_context(db, user, payload, x_org_id, x_workspace_id)
    return CurrentUser(user, settings, **context)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
DbSessionDep = Annotated[Session, Depends(get_db)]


def get_api_token_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> ApiTokenPrincipal:
    if credentials is None or not credentials.credentials.startswith("dp_"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="token de API requerido"
        )
    try:
        token = verify_token(db, credentials.credentials)
    except TokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from None
    return ApiTokenPrincipal(
        token_id=token.id,
        owner_type=token.owner_type,
        owner_id=token.owner_id,
        organization_id=token.company_id,
        workspace_id=token.workspace_id,
        scopes=list(token.scopes or []),
    )


ApiTokenPrincipalDep = Annotated[
    ApiTokenPrincipal, Depends(get_api_token_principal)
]


def require_manage_review_types(current: CurrentUserDep) -> CurrentUser:
    if current.company_role not in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente"
        )
    return current


def require_configure_reviews(current: CurrentUserDep) -> CurrentUser:
    if current.company_role not in {"owner", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente"
        )
    return current
