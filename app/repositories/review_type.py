"""Repositório de ReviewType."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ReviewType


class ReviewTypeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_slug(self, slug: str) -> ReviewType | None:
        return self.db.scalar(select(ReviewType).where(ReviewType.slug == slug))

    def list_all(self) -> list[ReviewType]:
        return list(self.db.scalars(select(ReviewType).order_by(ReviewType.slug)).all())

    def create(self, **kwargs) -> ReviewType:
        rt = ReviewType(**kwargs)
        self.db.add(rt)
        self.db.flush()
        return rt