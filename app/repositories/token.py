"""Repositório de API tokens."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ApiToken


class TokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(
        self,
        *,
        company_id: str,
        workspace_id: str | None,
        owner_type: str,
        owner_id: str,
        name: str,
        scopes: list[str],
        secret_hash: str,
        prefix: str,
        expires_at: datetime | None,
    ) -> ApiToken:
        record = ApiToken(
            company_id=company_id,
            workspace_id=workspace_id,
            owner_type=owner_type,
            owner_id=owner_id,
            name=name,
            scopes=list(scopes),
            secret_hash=secret_hash,
            prefix=prefix,
            expires_at=expires_at,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_by_hash(self, secret_hash: str) -> ApiToken | None:
        return self.db.scalar(
            select(ApiToken).where(ApiToken.secret_hash == secret_hash)
        )

    def refresh(self, record: ApiToken) -> None:
        self.db.refresh(record)

    def list_for_company(
        self, company_id: str, user_id: str, is_admin: bool
    ) -> list[ApiToken]:
        statement = select(ApiToken).where(ApiToken.company_id == company_id)
        if not is_admin:
            statement = statement.where(
                ApiToken.owner_type == "user", ApiToken.owner_id == user_id
            )
        return list(self.db.scalars(statement.order_by(ApiToken.created_at)).all())

    def get(self, token_id: str) -> ApiToken | None:
        return self.db.get(ApiToken, token_id)
