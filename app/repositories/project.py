"""Repositório de projetos."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import (
    Project,
    ProjectConfig,
    ProjectKnowledgeIndex,
    ProjectMembership,
    User,
)
from app.repositories.external.repo_scanner import default_project_config_types


class ProjectRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, project_id: str) -> Project | None:
        return self.db.get(Project, project_id)

    def list_by_company(self, company_id: str) -> list[Project]:
        return list(
            self.db.scalars(
                select(Project)
                .options(selectinload(Project.config))
                .where(Project.company_id == company_id)
            ).all()
        )

    def list_by_company_for_user(self, company_id: str, user_id: str) -> list[Project]:
        """Lista projetos da company onde o usuário é membro (ProjectMembership)."""
        return list(
            self.db.scalars(
                select(Project)
                .options(selectinload(Project.config))
                .join(
                    ProjectMembership,
                    ProjectMembership.project_id == Project.id,
                )
                .where(
                    Project.company_id == company_id,
                    ProjectMembership.user_id == user_id,
                )
            ).all()
        )

    def create(self, company_id: str, name: str, repo_url: str, type: str) -> Project:
        project = Project(
            company_id=company_id,
            name=name,
            repo_url=repo_url,
            type=type,
        )
        self.db.add(project)
        self.db.flush()
        return project

    def add_member(self, project_id: str, user_id: str, role: str) -> ProjectMembership:
        membership = ProjectMembership(
            project_id=project_id,
            user_id=user_id,
            role=role,
        )
        self.db.add(membership)
        self.db.flush()
        return membership

    def get_membership(
        self, project_id: str, user_id: str
    ) -> ProjectMembership | None:
        return self.db.scalar(
            select(ProjectMembership).where(
                ProjectMembership.project_id == project_id,
                ProjectMembership.user_id == user_id,
            )
        )

    def member_users(self, project_id: str) -> list[User]:
        return list(
            self.db.scalars(
                select(User)
                .join(ProjectMembership, ProjectMembership.user_id == User.id)
                .where(ProjectMembership.project_id == project_id)
            ).all()
        )

    def member_users_with_role(self, project_id: str) -> list[tuple[User, str]]:
        """Retorna (user, role) dos membros num único join (evita N+1)."""
        rows = self.db.execute(
            select(User, ProjectMembership.role)
            .join(ProjectMembership, ProjectMembership.user_id == User.id)
            .where(ProjectMembership.project_id == project_id)
            .order_by(User.email)
        ).all()
        return [(u, role) for u, role in rows]

    def ensure_config(self, project_id: str) -> ProjectConfig:
        config = self.db.scalar(
            select(ProjectConfig).where(ProjectConfig.project_id == project_id)
        )
        if config is None:
            config = ProjectConfig(
                project_id=project_id,
                types=default_project_config_types(),
            )
            self.db.add(config)
            self.db.flush()
        return config

    def get_config(self, project_id: str) -> ProjectConfig | None:
        return self.db.scalar(
            select(ProjectConfig).where(ProjectConfig.project_id == project_id)
        )

    def list_configs_by_company(self, company_id: str) -> list[ProjectConfig]:
        return list(
            self.db.scalars(
                select(ProjectConfig)
                .join(Project, ProjectConfig.project_id == Project.id)
                .where(Project.company_id == company_id)
            ).all()
        )

    def get_knowledge_index(self, project_id: str) -> ProjectKnowledgeIndex | None:
        return self.db.scalar(
            select(ProjectKnowledgeIndex).where(
                ProjectKnowledgeIndex.project_id == project_id
            )
        )

    def save_knowledge_index(
        self, project_id: str, files: list[str], metadata: dict, scanned_at: str
    ) -> ProjectKnowledgeIndex:
        index = self.get_knowledge_index(project_id)
        if index is None:
            index = ProjectKnowledgeIndex(
                project_id=project_id,
                files=files,
                meta=metadata,
                scanned_at=datetime.fromisoformat(scanned_at),
            )
            self.db.add(index)
        else:
            index.files = files
            index.meta = metadata
            index.scanned_at = datetime.fromisoformat(scanned_at)
        self.db.flush()
        return index