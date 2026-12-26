"""Supabase Auth provider: token verification and identity linking."""

import jwt
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.db.models import Identity, User


class AuthProviderError(Exception):
    pass


class SupabaseIdentity(BaseModel):
    subject: str
    email: str = ""
    email_verified: bool = False


def verify_supabase_token(token: str, settings: Settings) -> SupabaseIdentity:
    audience = settings.supabase_audience or None
    issuer = settings.supabase_issuer or None
    options = {"verify_aud": audience is not None}
    try:
        if settings.supabase_jwt_secret:
            payload = jwt.decode(
                token,
                settings.supabase_jwt_secret,
                algorithms=["HS256"],
                audience=audience,
                issuer=issuer,
                options=options,
            )
        elif settings.supabase_jwks_url:
            from jwt import PyJWKClient

            signing_key = PyJWKClient(settings.supabase_jwks_url).get_signing_key_from_jwt(
                token
            )
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256", "ES256"],
                audience=audience,
                issuer=issuer,
                options=options,
            )
        else:
            raise AuthProviderError(
                "SUPABASE_JWT_SECRET ou SUPABASE_JWKS_URL não configurado"
            )
    except jwt.ExpiredSignatureError as exc:
        raise AuthProviderError("token expirado") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthProviderError("token inválido") from exc

    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        raise AuthProviderError("token sem subject")
    return SupabaseIdentity(
        subject=subject,
        email=str(payload.get("email") or ""),
        email_verified=bool(payload.get("email_verified", False)),
    )


def _find_identity(db: Session, subject: str) -> Identity | None:
    return db.scalar(
        select(Identity).where(
            Identity.provider == "supabase", Identity.subject == subject
        )
    )


def resolve_supabase_user(db: Session, identity: SupabaseIdentity) -> User:
    existing = _find_identity(db, identity.subject)
    if existing is not None:
        user = db.get(User, existing.user_id)
        if user is None:
            raise AuthProviderError("identidade sem usuário")
        return user

    if not identity.email_verified or not identity.email:
        raise AuthProviderError("email não verificado")
    user = db.scalar(select(User).where(User.email == identity.email))
    if user is None:
        raise AuthProviderError("usuário não encontrado")

    db.add(
        Identity(
            user_id=user.id,
            provider="supabase",
            subject=identity.subject,
            email=identity.email,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        existing = _find_identity(db, identity.subject)
        if existing is not None:
            stored = db.get(User, existing.user_id)
            if stored is not None:
                return stored
        raise AuthProviderError("falha ao vincular identidade") from None
    return user
