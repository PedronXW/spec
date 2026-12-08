"""Serviço de projetos."""

from app.db.models import User
from app.db.session import SessionLocal
from app.domain.enums import ProjectRole
from app.repositories.project import ProjectRepository
from app.repositories.user import UserRepository
from app.services.errors import DuplicateMembershipError
from app.services.rbac import (
    NotFound,
    PermissionDenied,
    get_project_or_404,
)


def create_project(actor: User, name: str, repo_url: str, type: str) -> dict:
    if actor.company_id is None:
        raise PermissionDenied()

    with SessionLocal() as db:
        repo = ProjectRepository(db)
        project = repo.create(actor.company_id, name, repo_url, type)
        # actor vira owner do projeto
        repo.add_member(project.id, actor.id, ProjectRole.owner.value)
        db.commit()
        return {
            "id": project.id,
            "company_id": project.company_id,
            "name": project.name,
            "repo_url": project.repo_url,
            "type": project.type,
        }


def list_projects(actor: User) -> list[dict]:
    if actor.company_id is None:
        raise PermissionDenied()

    with SessionLocal() as db:
        projects = ProjectRepository(db).list_by_company(actor.company_id)
        return [
            {
                "id": p.id,
                "company_id": p.company_id,
                "name": p.name,
                "repo_url": p.repo_url,
                "type": p.type,
            }
            for p in projects
        ]


def get_project(actor: User, project_id: str) -> dict:
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        return {
            "id": project.id,
            "company_id": project.company_id,
            "name": project.name,
            "repo_url": project.repo_url,
            "type": project.type,
        }


def delete_project(actor: User, project_id: str) -> None:
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        role = ProjectRepository(db).get_membership(project_id, actor.id)
        if role is None or role.role not in {"owner", "admin"}:
            raise PermissionDenied()
        db.delete(project)
        db.commit()


def add_project_member(actor: User, project_id: str, email: str, role: str) -> dict:
    role_enum = ProjectRole(role)

    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()

        actor_membership = ProjectRepository(db).get_membership(project_id, actor.id)
        if actor_membership is None or actor_membership.role not in {"owner", "admin"}:
            raise PermissionDenied()

        # apenas o owner do projeto designa owners; admin limita a admin/member
        if role_enum is ProjectRole.owner and actor_membership.role != "owner":
            raise PermissionDenied("apenas o owner do projeto pode designar owners")

        target = UserRepository(db).get_by_email(email)
        if target is None or target.company_id != actor.company_id:
            raise NotFound()

        repo = ProjectRepository(db)
        if repo.get_membership(project_id, target.id) is not None:
            raise DuplicateMembershipError()

        membership = repo.add_member(project_id, target.id, role_enum.value)
        db.commit()
        return {
            "id": membership.id,
            "project_id": membership.project_id,
            "user_id": membership.user_id,
            "role": membership.role,
        }