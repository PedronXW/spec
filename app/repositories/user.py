"""Repositório de usuários."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def get_by_id(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def create(
        self,
        email: str,
        password_hash: str,
        company_id: str,
        company_role: str,
    ) -> User:
        user = User(
            email=email,
            password_hash=password_hash,
            company_id=company_id,
            company_role=company_role,
        )
        self.db.add(user)
        self.db.flush()
        return user