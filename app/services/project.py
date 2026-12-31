"""Serviço de projetos."""

from sqlalchemy.orm import Session

from app.config.settings import Settings, get_settings
from app.db.models import User
from app.domain.capabilities import merged_capabilities, normalize_capabilities
from app.domain.enums import ProjectRole
from app.domain.errors import ScanError as ScanError
from app.repositories.external.git import GitRepository
from app.repositories.external.scanner import RepoScannerRepository
from app.repositories.project import ProjectRepository
from app.repositories.review_type import ReviewTypeRepository
from app.repositories.tenant import OrganizationRepository, WorkspaceRepository
from app.repositories.user import UserRepository
from app.services.errors import DuplicateMembershipError
from app.services.rbac import (
    NotFound,
    PermissionDenied,
    get_project_for_actor,
    require_project_access,
    require_project_admin,
)


class RepoCreationError(Exception):
    pass


def _create_github_repo(settings: Settings, name: str, description: str, private: bool | None) -> str:
    """Cria um repositório no GitHub e retorna a URL (privado por default)."""
    if settings.github_provider != "github":
        raise RepoCreationError("criação de repositório requer github_provider=github")
    if not settings.github_token:
        raise RepoCreationError("github_token não configurado")
    if settings.github_repos_private:
        effective_private = True
    else:
        effective_private = True if private is None else private
    try:
        return GitRepository(settings).create_repository(
            name=name,
            description=description,
            private=effective_private,
        )
    except Exception as e:  # noqa: BLE001 — GithubException e afins
        raise RepoCreationError(f"falha ao criar repositório no GitHub: {type(e).__name__}") from None


def create_project(
    db: Session,
    actor: User,
    name: str,
    type: str,
    repo_url: str | None = None,
    create_repo: dict | None = None,
    organization_id: str | None = None,
    workspace_id: str | None = None,
) -> dict:
    tenant_id = organization_id or actor.company_id
    if tenant_id is None:
        raise PermissionDenied()
    if actor.company_role not in {"owner", "admin"}:
        raise PermissionDenied()

    settings = get_settings()
    if create_repo:
        repo_url = _create_github_repo(
            settings,
            name=create_repo["name"],
            description=create_repo.get("description", ""),
            private=create_repo.get("private"),
        )
    elif not repo_url:
        raise RepoCreationError("informe repo_url ou create_repo")

    repo = ProjectRepository(db)
    project = repo.create(tenant_id, name, repo_url, type)
    if OrganizationRepository(db).get(tenant_id) is not None:
        workspaces = WorkspaceRepository(db)
        workspace = workspaces.get(workspace_id) if workspace_id else None
        if workspace is None or workspace.organization_id != tenant_id:
            workspace = workspaces.first_or_create_default(tenant_id)
        project.organization_id = tenant_id
        project.workspace_id = workspace.id
    repo.add_member(project.id, actor.id, ProjectRole.owner.value)
    config = repo.ensure_config(project.id)
    if create_repo:
        config.repo_name = create_repo["name"]
        config.repo_description = create_repo.get("description", "")
        config.repo_private = (
            settings.github_repos_private
            if settings.github_repos_private
            else (True if create_repo.get("private") is None else create_repo["private"])
        )
    db.commit()
    return {
        "id": project.id,
        "company_id": project.company_id,
        "organization_id": project.organization_id,
        "workspace_id": project.workspace_id,
        "name": project.name,
        "repo_url": project.repo_url,
        "type": project.type,
    }


def _project_out(db: Session, project) -> dict:
    """Serializa um projeto com descrição (repo_description do config)."""
    config = project.config if "config" in project.__dict__ else ProjectRepository(db).get_config(project.id)
    return {
        "id": project.id,
        "company_id": project.company_id,
        "organization_id": project.organization_id,
        "workspace_id": project.workspace_id,
        "name": project.name,
        "repo_url": project.repo_url,
        "type": project.type,
        "description": config.repo_description if config else "",
    }


def list_projects(db: Session, actor: User) -> list[dict]:
    if actor.company_id is None:
        raise PermissionDenied()
    repo = ProjectRepository(db)
    if actor.company_role in {"owner", "admin"}:
        projects = repo.list_by_company(actor.company_id)
    else:
        projects = repo.list_by_company_for_user(actor.company_id, actor.id)
    return [_project_out(db, p) for p in projects]


def get_project(db: Session, actor: User, project_id: str) -> dict:
    project = require_project_access(db, project_id, actor)
    return _project_out(db, project)


def delete_project(db: Session, actor: User, project_id: str) -> None:
    project = require_project_admin(db, project_id, actor)
    db.delete(project)
    db.commit()


def add_project_member(
    db: Session, actor: User, project_id: str, email: str, role: str
) -> dict:
    role_enum = ProjectRole(role)
    get_project_for_actor(db, project_id, actor)

    actor_membership = ProjectRepository(db).get_membership(project_id, actor.id)
    if actor_membership is None or actor_membership.role not in {"owner", "admin"}:
        raise PermissionDenied()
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


def scan_project(db: Session, actor: User, project_id: str) -> dict:
    project = require_project_admin(db, project_id, actor)
    repo_url = project.repo_url

    result = RepoScannerRepository().scan(repo_url)

    index = ProjectRepository(db).save_knowledge_index(
        project_id, result.files, result.metadata, result.scanned_at
    )
    db.commit()
    return {
        "index": {
            "files": index.files,
            "metadata": index.meta,
            "scanned_at": index.scanned_at.isoformat(),
        }
    }


class InvalidReviewSlugsError(Exception):
    """Slugs de revisão desconhecidos ou de outra empresa."""


def _default_review_slugs(db: Session, company_id: str) -> list[str]:
    return ReviewTypeRepository(db).list_slugs(company_id, enabled_only=True)


def _resolved_review_slugs(db: Session, company_id: str, config) -> list[str]:
    if config.review_slugs is None:
        return _default_review_slugs(db, company_id)
    return config.review_slugs


def _config_out(db: Session, config) -> dict:
    return {
        "review_slugs": _resolved_review_slugs(db, config.project.company_id, config),
        "merge_policy": config.merge_policy,
        "require_spec_approval": bool(config.require_spec_approval),
        "artifact_language": config.artifact_language,
        "capabilities": merged_capabilities(config.capabilities),
        "types": config.types,
        "repo_private": config.repo_private,
        "repo_name": config.repo_name or "",
        "repo_description": config.repo_description or "",
    }


def get_project_config(db: Session, actor: User, project_id: str) -> dict:
    require_project_admin(db, project_id, actor)
    config = ProjectRepository(db).ensure_config(project_id)
    return _config_out(db, config)


def update_project_config(
    db: Session,
    actor: User,
    project_id: str,
    review_slugs: list[str] | None = None,
    merge_policy: str | None = None,
    require_spec_approval: bool | None = None,
    artifact_language: str | None = None,
    capabilities: dict | None = None,
    types: dict | None = None,
    repo_private: bool | None = None,
    repo_name: str | None = None,
    repo_description: str | None = None,
) -> dict:
    project = require_project_admin(db, project_id, actor)

    config = ProjectRepository(db).ensure_config(project_id)
    if review_slugs is not None:
        valid = set(ReviewTypeRepository(db).list_slugs(project.company_id))
        if not set(review_slugs) <= valid:
            raise InvalidReviewSlugsError()
        config.review_slugs = review_slugs
    if merge_policy is not None:
        config.merge_policy = merge_policy
    if require_spec_approval is not None:
        config.require_spec_approval = require_spec_approval
    if artifact_language is not None:
        config.artifact_language = artifact_language
    if capabilities is not None:
        config.capabilities = merged_capabilities(normalize_capabilities(capabilities))
    if types is not None:
        config.types = types
    if repo_private is not None:
        config.repo_private = repo_private
    if repo_name is not None:
        config.repo_name = repo_name
    if repo_description is not None:
        config.repo_description = repo_description
    db.commit()
    return _config_out(db, config)


def list_project_members(db: Session, actor: User, project_id: str) -> list[dict]:
    """Lista os membros de um projeto com role (acessível a quem tem acesso)."""
    require_project_access(db, project_id, actor)
    rows = ProjectRepository(db).member_users_with_role(project_id)
    return [{"id": u.id, "email": u.email, "role": role} for u, role in rows]
