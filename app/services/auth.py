"""Serviço de autenticação (registro, login, JWT)."""

import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.config.settings import Settings
from app.db.session import SessionLocal
from app.domain.enums import CompanyRole
from app.repositories.company import CompanyRepository
from app.repositories.user import UserRepository
from app.services.security import hash_password, verify_password

_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode("utf-8")


class AuthError(Exception):
    pass


class DuplicateEmailError(Exception):
    pass


def _issue_tokens(user_id: str, company_id: str, company_role: str, settings: Settings) -> dict:
    now = datetime.now(UTC)
    access_exp = now + timedelta(minutes=settings.jwt_expires_minutes)
    refresh_exp = now + timedelta(days=settings.jwt_refresh_days)

    payload = {
        "sub": user_id,
        "company_id": company_id,
        "company_role": company_role,
        "jti": uuid.uuid4().hex,
    }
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

            company = CompanyRepository(db).create(company_name)
            user = users.create(email, hash_password(password), company.id, CompanyRole.owner.value)
            db.commit()

            assert user.company_id is not None
            tokens = _issue_tokens(user.id, user.company_id, user.company_role, self.settings)
            return {
                **tokens,
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "company_id": user.company_id,
                    "company_role": user.company_role,
                },
            }

    def login(self, email: str, password: str) -> dict:
        with SessionLocal() as db:
            user = UserRepository(db).get_by_email(email)
            if user is None:
                # equaliza o tempo da resposta para evitar enumeração de email
                verify_password(password, _DUMMY_HASH)
                raise AuthError("credenciais inválidas")
            if not verify_password(password, user.password_hash):
                raise AuthError("credenciais inválidas")

            assert user.company_id is not None
            tokens = _issue_tokens(user.id, user.company_id, user.company_role, self.settings)
            return {
                **tokens,
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "company_id": user.company_id,
                    "company_role": user.company_role,
                },
            }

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
            if user is None or user.company_id is None:
                raise AuthError("usuário não encontrado")
            tokens = _issue_tokens(
                user.id, user.company_id, user.company_role, self.settings
            )
            return {
                **tokens,
                "user": {
                    "id": user.id,
                    "email": user.email,
                    "company_id": user.company_id,
                    "company_role": user.company_role,
                },
            }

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