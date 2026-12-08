"""Dependências FastAPI: CurrentUser e guards RBAC."""

from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config.settings import Settings, get_settings
from app.db.models import User
from app.db.session import get_db
from app.repositories.user import UserRepository
from app.services.rbac import (
    can_manage_review_types,
)

bearer = HTTPBearer(auto_error=False)


class CurrentUser:
    """Usuário autenticado (carrega dados + permission helpers)."""

    def __init__(self, user: User, settings: Settings) -> None:
        self.user = user
        self.settings = settings

    @property
    def id(self) -> str:
        return self.user.id

    @property
    def email(self) -> str:
        return self.user.email

    @property
    def company_id(self) -> str | None:
        return self.user.company_id

    @property
    def company_role(self) -> str:
        return self.user.company_role


def _decode_token(token: str, settings: Settings) -> dict:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> CurrentUser:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="autenticação requerida")
    try:
        payload = _decode_token(credentials.credentials, settings)
        if payload.get("type") != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token expirado") from None
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido") from None

    sub = payload.get("sub")
    if not isinstance(sub, str):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="token inválido")

    user = UserRepository(db).get_by_id(sub)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="usuário não encontrado")
    return CurrentUser(user, settings)


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]


def require_manage_review_types(current: CurrentUserDep) -> CurrentUser:
    if not can_manage_review_types(current.user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente")
    return current


def require_configure_reviews(current: CurrentUserDep) -> CurrentUser:
    if current.company_role not in {"owner", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente")
    return current