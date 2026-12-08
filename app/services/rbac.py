"""Verificação de permissões (RBAC)."""

from sqlalchemy.orm import Session

from app.db.models import Project, User
from app.repositories.project import ProjectRepository


class PermissionDenied(Exception):
    pass


class NotFound(Exception):
    pass


def _project_role(db: Session, project_id: str, user: User) -> str | None:
    membership = ProjectRepository(db).get_membership(project_id, user.id)
    return membership.role if membership else None


def require_company_role(user: User, allowed: set[str]) -> None:
    if user.company_role not in allowed:
        raise PermissionDenied()


def require_project_role(db: Session, project_id: str, user: User, allowed: set[str]) -> None:
    role = _project_role(db, project_id, user)
    if role is None:
        raise NotFound()
    if role not in allowed:
        raise PermissionDenied()


def get_project_or_404(db: Session, project_id: str) -> Project:
    project = ProjectRepository(db).get_by_id(project_id)
    if project is None:
        raise NotFound()
    return project


def can_configure_reviews(db: Session, project_id: str, user: User) -> bool:
    if user.company_role in {"owner", "admin"}:
        return True
    role = _project_role(db, project_id, user)
    return role in {"owner", "admin"}


def can_manage_review_types(user: User) -> bool:
    return user.company_role in {"owner", "admin"}