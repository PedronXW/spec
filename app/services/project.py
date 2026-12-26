"""Serviço de projetos."""

from app.config.settings import Settings, get_settings
from app.db.models import Organization, User, Workspace
from app.db.session import SessionLocal
from app.domain.capabilities import (
    merged_capabilities,
    normalize_capabilities,
)
from app.domain.enums import ProjectRole
from app.projects.scanner import scan_repo
from app.repositories.project import ProjectRepository
from app.repositories.review_type import ReviewTypeRepository
from app.repositories.user import UserRepository
from app.runner.git_ops import get_git_provider
from app.services.errors import DuplicateMembershipError
from app.services.rbac import (
    NotFound,
    PermissionDenied,
    get_project_or_404,
)


class RepoCreationError(Exception):
    pass


def _create_github_repo(settings: Settings, name: str, description: str, private: bool | None) -> str:
    """Cria um repositório no GitHub e retorna a URL (privado por default)."""
    if settings.github_provider != "github":
        raise RepoCreationError("criação de repositório requer github_provider=github")
    if not settings.github_token:
        raise RepoCreationError("github_token não configurado")
    # política da plataforma: se github_repos_private=True, ignora private=false do cliente
    if settings.github_repos_private:
        effective_private = True
    else:
        effective_private = True if private is None else private
    provider = get_git_provider(settings)
    try:
        return provider.create_repository(
            name=name,
            description=description,
            private=effective_private,
        )
    except Exception as e:  # noqa: BLE001 — GithubException e afins
        raise RepoCreationError(f"falha ao criar repositório no GitHub: {type(e).__name__}") from None


def create_project(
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
    # apenas owner/admin da company criam projetos (member só cria demandas)
    if actor.company_role not in {"owner", "admin"}:
        raise PermissionDenied()

    settings = get_settings()

    # criação de repositório na plataforma
    if create_repo:
        repo_url = _create_github_repo(
            settings,
            name=create_repo["name"],
            description=create_repo.get("description", ""),
            private=create_repo.get("private"),
        )
    elif not repo_url:
        raise RepoCreationError("informe repo_url ou create_repo")

    with SessionLocal() as db:
        repo = ProjectRepository(db)
        project = repo.create(tenant_id, name, repo_url, type)
        organization = db.get(Organization, tenant_id)
        if organization is not None:
            workspace = db.get(Workspace, workspace_id) if workspace_id else None
            if workspace is None or workspace.organization_id != tenant_id:
                workspace = db.query(Workspace).filter_by(organization_id=tenant_id).first()
            if workspace is None:
                workspace = Workspace(
                    organization_id=tenant_id, name="Default", slug="default"
                )
                db.add(workspace)
                db.flush()
            project.organization_id = tenant_id
            project.workspace_id = workspace.id
        # actor vira owner do projeto
        repo.add_member(project.id, actor.id, ProjectRole.owner.value)
        config = repo.ensure_config(project.id)
        if create_repo:
            config.repo_name = create_repo["name"]
            config.repo_description = create_repo.get("description", "")
            # espelha a política efetiva (privado forçado quando github_repos_private)
            config.repo_private = settings.github_repos_private if settings.github_repos_private else (True if create_repo.get("private") is None else create_repo["private"])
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


def _project_out(db, project) -> dict:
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


def list_projects(actor: User) -> list[dict]:
    if actor.company_id is None:
        raise PermissionDenied()

    with SessionLocal() as db:
        repo = ProjectRepository(db)
        if actor.company_role in {"owner", "admin"}:
            projects = repo.list_by_company(actor.company_id)
        else:
            projects = repo.list_by_company_for_user(actor.company_id, actor.id)
        return [_project_out(db, p) for p in projects]


def get_project(actor: User, project_id: str) -> dict:
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, project_id, actor)
        return _project_out(db, project)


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


def _require_project_access(db, project_id: str, actor: User) -> None:
    """Exige acesso ao projeto: owner/admin da company ou membro (membership)."""
    if actor.company_role in {"owner", "admin"}:
        return
    membership = ProjectRepository(db).get_membership(project_id, actor.id)
    if membership is None:
        raise PermissionDenied()


def _require_project_owner_or_admin(db, project_id: str, actor: User) -> None:
    membership = ProjectRepository(db).get_membership(project_id, actor.id)
    if membership is None or membership.role not in {"owner", "admin"}:
        raise PermissionDenied()


def scan_project(actor: User, project_id: str) -> dict:
    # valida acesso e captura o repo_url ANTES do scan (fora da session longa)
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_owner_or_admin(db, project_id, actor)
        repo_url = project.repo_url

    result = scan_repo(repo_url)

    with SessionLocal() as db:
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


def _default_review_slugs(db, company_id: str) -> list[str]:
    return ReviewTypeRepository(db).list_slugs(company_id, enabled_only=True)


def _resolved_review_slugs(db, company_id: str, config) -> list[str]:
    """None = não configurado (usa as revisões habilitadas da empresa); [] = nenhuma."""
    if config.review_slugs is None:
        return _default_review_slugs(db, company_id)
    return config.review_slugs


def _config_out(db, config) -> dict:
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


def get_project_config(actor: User, project_id: str) -> dict:
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_owner_or_admin(db, project_id, actor)
        config = ProjectRepository(db).ensure_config(project_id)
        return _config_out(db, config)


def update_project_config(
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
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_owner_or_admin(db, project_id, actor)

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
            config.capabilities = merged_capabilities(
                normalize_capabilities(capabilities)
            )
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


def list_project_members(actor: User, project_id: str) -> list[dict]:
    """Lista os membros de um projeto com role (acessível a quem tem acesso ao projeto)."""
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, project_id, actor)

        rows = ProjectRepository(db).member_users_with_role(project_id)
        return [
            {"id": u.id, "email": u.email, "role": role}
            for u, role in rows
        ]
