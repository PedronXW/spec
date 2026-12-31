"""Serviço de autenticação (registro, login, JWT) com contexto de tenancy."""

import re
import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.db.models import User
from app.domain.enums import CompanyRole
from app.repositories.tenant import (
    CompanyRepository,
    MembershipRepository,
    OrganizationRepository,
    WorkspaceRepository,
)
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


def _context(db: Session, user: User) -> dict:
    """Resolve organização/workspace ativos (para tokens e respostas)."""
    memberships = MembershipRepository(db)
    membership = memberships.org_for_user(user.id)
    organization_id = membership.organization_id if membership else None
    organization_role = membership.role if membership else None

    workspace_id = None
    workspace_role = None
    if organization_id is not None:
        ws_membership = memberships.workspace_for_user(user.id, organization_id)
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
    def __init__(self, settings: Settings, db: Session) -> None:
        self.settings = settings
        self.db = db

    def _repos(self):
        return (
            UserRepository(self.db),
            OrganizationRepository(self.db),
            CompanyRepository(self.db),
            WorkspaceRepository(self.db),
            MembershipRepository(self.db),
        )

    def register(self, email: str, password: str, company_name: str) -> dict:
        if not email or not password:
            raise AuthError("email e password são obrigatórios")

        users, organizations, companies, workspaces, memberships = self._repos()
        if users.get_by_email(email):
            raise DuplicateEmailError("email já cadastrado")

        organization = organizations.create(
            company_name,
            f"{_slugify(company_name)}-{uuid.uuid4().hex[:6]}",
        )
        companies.create(organization.id, company_name)
        workspace = workspaces.first_or_create_default(organization.id)

        user = users.create(
            email,
            hash_password(password),
            organization.id,
            CompanyRole.owner.value,
        )
        memberships.add_org(organization.id, user.id, "owner")
        memberships.add_workspace(workspace.id, user.id, "admin")
        self.db.commit()

        context = _context(self.db, user)
        tokens = _issue_tokens(user.id, context, self.settings)
        return {**tokens, "user": _user_payload(user, context)}

    def login(self, email: str, password: str) -> dict:
        user = UserRepository(self.db).get_by_email(email)
        if user is None:
            verify_password(password, _DUMMY_HASH)
            raise AuthError("credenciais inválidas")
        if not verify_password(password, user.password_hash):
            raise AuthError("credenciais inválidas")

        context = _context(self.db, user)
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

        user = UserRepository(self.db).get_by_id(sub)
        if user is None:
            raise AuthError("usuário não encontrado")
        context = _context(self.db, user)
        tokens = _issue_tokens(user.id, context, self.settings)
        return {**tokens, "user": _user_payload(user, context)}

    def change_password(self, user_id: str, current_password: str, new_password: str) -> None:
        if not new_password:
            raise AuthError("nova senha é obrigatória")
        if len(new_password) < 8:
            raise AuthError("nova senha deve ter pelo menos 8 caracteres")

        user = UserRepository(self.db).get_by_id(user_id)
        if user is None:
            raise AuthError("usuário não encontrado")
        if not verify_password(current_password, user.password_hash):
            raise AuthError("senha atual incorreta")
        user.password_hash = hash_password(new_password)
        self.db.commit()
