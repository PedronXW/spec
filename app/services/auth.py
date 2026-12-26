"""Serviço de autenticação (registro, login, JWT) com contexto de tenancy."""

import re
import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from sqlalchemy import select

from app.config.settings import Settings
from app.db.models import (
    Company,
    Organization,
    OrganizationMembership,
    User,
    Workspace,
    WorkspaceMembership,
)
from app.db.session import SessionLocal
from app.domain.enums import CompanyRole
from app.repositories.user import UserRepository
from app.services.security import hash_password, verify_password

_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode("utf-8")


class AuthError(Exception):
    pass


class DuplicateEmailError(Exception):
    pass


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "org"


def _context(db, user: User) -> dict:
    """Resolve organização/workspace ativos (para tokens e respostas)."""
    membership = db.scalar(
        select(OrganizationMembership)
        .where(OrganizationMembership.user_id == user.id)
        .order_by(OrganizationMembership.created_at)
    )
    if membership is not None:
        organization_id = membership.organization_id
        organization_role = membership.role
    else:
        organization_id = None
        organization_role = None

    workspace_id = None
    workspace_role = None
    if organization_id is not None:
        ws_membership = db.scalar(
            select(WorkspaceMembership)
            .join(Workspace, Workspace.id == WorkspaceMembership.workspace_id)
            .where(
                WorkspaceMembership.user_id == user.id,
                Workspace.organization_id == organization_id,
            )
            .order_by(WorkspaceMembership.created_at)
        )
        if ws_membership is not None:
            workspace_id = ws_membership.workspace_id
            workspace_role = ws_membership.role

    return {
        "company_id": organization_id,
        "organization_id": organization_id,
        "workspace_id": workspace_id,
        "company_role": organization_role,
        "organization_role": organization_role,
        "workspace_role": workspace_role,
    }


def _issue_tokens(user_id: str, context: dict, settings: Settings) -> dict:
    now = datetime.now(UTC)
    access_exp = now + timedelta(minutes=settings.jwt_expires_minutes)
    refresh_exp = now + timedelta(days=settings.jwt_refresh_days)

    payload = {"sub": user_id, **context, "jti": uuid.uuid4().hex}
    access = jwt.encode(
        {**payload, "exp": access_exp, "type": "access"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    refresh = jwt.encode(
        {**payload, "exp": refresh_exp, "type": "refresh"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    return {
        "access_token": access,
        "refresh_token": refresh,
        "expires_in": settings.jwt_expires_minutes * 60,
    }


def _user_payload(user: User, context: dict) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "company_id": context["company_id"],
        "company_role": context["company_role"],
        "organization_id": context["organization_id"],
        "workspace_id": context["workspace_id"],
        "organization_role": context["organization_role"],
        "workspace_role": context["workspace_role"],
    }


class AuthService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def register(self, email: str, password: str, company_name: str) -> dict:
        if not email or not password:
            raise AuthError("email e password são obrigatórios")

        with SessionLocal() as db:
            users = UserRepository(db)
            if users.get_by_email(email):
                raise DuplicateEmailError("email já cadastrado")

            organization = Organization(
                name=company_name,
                slug=f"{_slugify(company_name)}-{uuid.uuid4().hex[:6]}",
            )
            db.add(organization)
            db.flush()
            db.add(Company(id=organization.id, name=company_name))
            workspace = Workspace(
                organization_id=organization.id, name="Default", slug="default"
            )
            db.add(workspace)
            db.flush()

            user = users.create(
                email,
                hash_password(password),
                organization.id,
                CompanyRole.owner.value,
            )
            db.add(
                OrganizationMembership(
                    organization_id=organization.id,
                    user_id=user.id,
                    role="owner",
                )
            )
            db.add(
                WorkspaceMembership(
                    workspace_id=workspace.id, user_id=user.id, role="admin"
                )
            )
            db.commit()

            context = _context(db, user)
            tokens = _issue_tokens(user.id, context, self.settings)
            return {**tokens, "user": _user_payload(user, context)}

    def login(self, email: str, password: str) -> dict:
        with SessionLocal() as db:
            user = UserRepository(db).get_by_email(email)
            if user is None:
                verify_password(password, _DUMMY_HASH)
                raise AuthError("credenciais inválidas")
            if not verify_password(password, user.password_hash):
                raise AuthError("credenciais inválidas")

            context = _context(db, user)
            tokens = _issue_tokens(user.id, context, self.settings)
            return {**tokens, "user": _user_payload(user, context)}

    def refresh(self, refresh_token: str) -> dict:
        try:
            payload = jwt.decode(
                refresh_token,
                self.settings.jwt_secret,
                algorithms=[self.settings.jwt_algorithm],
                options={"require": ["exp", "sub"]},
            )
        except jwt.ExpiredSignatureError:
            raise AuthError("refresh token expirado") from None
        except jwt.InvalidTokenError:
            raise AuthError("refresh token inválido") from None

        if payload.get("type") != "refresh":
            raise AuthError("token não é refresh")
        sub = payload.get("sub")
        if not isinstance(sub, str):
            raise AuthError("refresh token inválido")

        with SessionLocal() as db:
            user = UserRepository(db).get_by_id(sub)
            if user is None:
                raise AuthError("usuário não encontrado")
            context = _context(db, user)
            tokens = _issue_tokens(user.id, context, self.settings)
            return {**tokens, "user": _user_payload(user, context)}

    def change_password(self, user_id: str, current_password: str, new_password: str) -> None:
        if not new_password:
            raise AuthError("nova senha é obrigatória")
        if len(new_password) < 8:
            raise AuthError("nova senha deve ter pelo menos 8 caracteres")

        with SessionLocal() as db:
            user = UserRepository(db).get_by_id(user_id)
            if user is None:
                raise AuthError("usuário não encontrado")
            if not verify_password(current_password, user.password_hash):
                raise AuthError("senha atual incorreta")
            user.password_hash = hash_password(new_password)
            db.commit()
