"""Repositório de ReviewType."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ReviewType


class ReviewTypeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_slug(self, company_id: str, slug: str) -> ReviewType | None:
        return self.db.scalar(
            select(ReviewType).where(
                ReviewType.company_id == company_id,
                ReviewType.slug == slug,
            )
        )

    def list_all(self, company_id: str) -> list[ReviewType]:
        return list(
            self.db.scalars(
                select(ReviewType)
                .where(ReviewType.company_id == company_id)
                .order_by(ReviewType.slug)
            ).all()
        )

    def list_slugs(self, company_id: str, enabled_only: bool = False) -> list[str]:
        q = select(ReviewType.slug).where(ReviewType.company_id == company_id)
        if enabled_only:
            q = q.where(ReviewType.enabled.is_(True))
        return list(self.db.scalars(q.order_by(ReviewType.slug)).all())

    def create(self, **kwargs) -> ReviewType:
        rt = ReviewType(**kwargs)
        self.db.add(rt)
        self.db.flush()
        return rt