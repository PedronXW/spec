"""Unit of Work: boundary transacional e acesso aos repositórios."""

from types import TracebackType

from sqlalchemy.orm import Session

from app.db.session import SessionLocal
from app.repositories.demand import DemandRepository, JobRepository
from app.repositories.project import ProjectRepository
from app.repositories.review_type import ReviewTypeRepository
from app.repositories.tenant import (
    CompanyRepository,
    MembershipRepository,
    OrganizationRepository,
    WorkspaceRepository,
)
from app.repositories.user import UserRepository


class UnitOfWork:
    def __init__(self, session_factory=SessionLocal) -> None:
        self._session_factory = session_factory
        self.db: Session
        self.users: UserRepository
        self.projects: ProjectRepository
        self.review_types: ReviewTypeRepository
        self.demands: DemandRepository
        self.jobs: JobRepository
        self.organizations: OrganizationRepository
        self.companies: CompanyRepository
        self.workspaces: WorkspaceRepository
        self.memberships: MembershipRepository
        self._committed = False

    def __enter__(self) -> "UnitOfWork":
        self.db = self._session_factory()
        self.users = UserRepository(self.db)
        self.projects = ProjectRepository(self.db)
        self.review_types = ReviewTypeRepository(self.db)
        self.demands = DemandRepository(self.db)
        self.jobs = JobRepository(self.db)
        self.organizations = OrganizationRepository(self.db)
        self.companies = CompanyRepository(self.db)
        self.workspaces = WorkspaceRepository(self.db)
        self.memberships = MembershipRepository(self.db)
        return self

    def commit(self) -> None:
        self.db.commit()
        self._committed = True

    def rollback(self) -> None:
        self.db.rollback()

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc_type is not None or not self._committed:
            self.db.rollback()
        self.db.close()
