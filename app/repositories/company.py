"""Repositório de companies."""

from sqlalchemy.orm import Session

from app.db.models import Company


class CompanyRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, name: str) -> Company:
        company = Company(name=name)
        self.db.add(company)
        self.db.flush()
        return company

    def get_by_id(self, company_id: str) -> Company | None:
        return self.db.get(Company, company_id)