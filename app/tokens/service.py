"""API tokens: criação, verificação, revogação e escopos."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.db.models import ApiToken
from app.repositories.token import TokenRepository

ALLOWED_SCOPES = {
    "runs:write",
    "reviews:write",
    "events:write",
    "events:read",
    "audit:read",
    "scim:users",
    "admin",
}
OWNER_TYPES = {"user", "org", "project"}


class TokenError(Exception):
    pass


class TokenScopeError(Exception):
    pass


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


def _expired(value: datetime | None) -> bool:
    if value is None:
        return False
    now = _now()
    if value.tzinfo is None:
        now = now.replace(tzinfo=None)
    return value < now


def create_token(
    db: Session,
    *,
    company_id: str,
    workspace_id: str | None,
    owner_type: str,
    owner_id: str,
    scopes: list[str],
    name: str = "",
    expires_in_days: int | None = None,
) -> tuple[ApiToken, str]:
    if owner_type not in OWNER_TYPES:
        raise TokenError("owner_type inválido")
    invalid = set(scopes) - ALLOWED_SCOPES
    if invalid:
        raise TokenError(f"escopos inválidos: {sorted(invalid)}")
    if expires_in_days is not None and expires_in_days <= 0:
        raise TokenError("expires_in_days deve ser positivo")

    plaintext = f"dp_{owner_type}_{secrets.token_urlsafe(32)}"
    repo = TokenRepository(db)
    record = repo.add(
        company_id=company_id,
        workspace_id=workspace_id,
        owner_type=owner_type,
        owner_id=owner_id,
        name=name,
        scopes=scopes,
        secret_hash=_hash(plaintext),
        prefix=plaintext[:12],
        expires_at=(
            _now() + timedelta(days=expires_in_days)
            if expires_in_days is not None
            else None
        ),
    )
    db.commit()
    repo.refresh(record)
    return record, plaintext


def verify_token(db: Session, plaintext: str) -> ApiToken:
    if not plaintext.startswith("dp_"):
        raise TokenError("token inválido")
    repo = TokenRepository(db)
    record = repo.get_by_hash(_hash(plaintext))
    if record is None:
        raise TokenError("token inválido")
    if record.revoked_at is not None or _expired(record.expires_at):
        raise TokenError("token revogado ou expirado")
    record.last_used_at = _now()
    db.commit()
    repo.refresh(record)
    return record


def revoke_token(db: Session, record: ApiToken) -> None:
    record.revoked_at = _now()
    db.commit()


def ensure_scope(record: ApiToken, scope: str) -> None:
    if scope in record.scopes or "admin" in record.scopes:
        return
    raise TokenScopeError(f"escopo ausente: {scope}")
