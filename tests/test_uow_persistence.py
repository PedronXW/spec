"""F-056: UnitOfWork, repositórios de persistência e RBAC centralizado."""

from pathlib import Path

from app.db.uow import UnitOfWork
from app.repositories.demand import DemandRepository, JobRepository
from app.repositories.event import EventRepository
from app.repositories.project import ProjectRepository
from app.repositories.review_type import ReviewTypeRepository
from app.repositories.scim import ScimRepository
from app.repositories.tenant import (
    CompanyRepository,
    MembershipRepository,
    OrganizationRepository,
    WorkspaceRepository,
)
from app.repositories.token import TokenRepository
from app.repositories.user import UserRepository

ROOT = Path(__file__).resolve().parents[1]
SERVICES = ROOT / "app" / "services"


def test_unit_of_work_exposes_repositories():
    with UnitOfWork() as uow:
        assert isinstance(uow.users, UserRepository)
        assert isinstance(uow.projects, ProjectRepository)
        assert isinstance(uow.review_types, ReviewTypeRepository)
        assert isinstance(uow.demands, DemandRepository)
        assert isinstance(uow.jobs, JobRepository)
        assert isinstance(uow.organizations, OrganizationRepository)
        assert isinstance(uow.companies, CompanyRepository)
        assert isinstance(uow.workspaces, WorkspaceRepository)
        assert isinstance(uow.memberships, MembershipRepository)


def test_services_do_not_open_sessions_or_query_directly():
    for path in SERVICES.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "SessionLocal" not in text, path
        assert "select(" not in text, path


def test_rbac_is_the_single_project_access_helper():
    for name in ("demand.py", "project.py", "review.py", "preview.py"):
        text = (SERVICES / name).read_text(encoding="utf-8")
        assert "def _require_project_access" not in text, name
        assert "require_project_access" in text, name


def test_persistence_repositories_exist():
    assert OrganizationRepository
    assert CompanyRepository
    assert WorkspaceRepository
    assert MembershipRepository
    assert TokenRepository
    assert EventRepository
    assert ScimRepository


def test_docs_feature_cites_acs():
    content = (ROOT / "docs/features/F-056-persistence-uow-rbac.md").read_text(
        encoding="utf-8"
    )
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
