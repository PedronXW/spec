"""Serviço de revisão humana (start/approve/reject + merge)."""

from app.db.models import User
from app.db.session import SessionLocal
from app.domain.enums import DemandStatus
from app.repositories.demand import DemandRepository
from app.repositories.project import ProjectRepository
from app.services.errors import DomainError
from app.services.rbac import NotFound, PermissionDenied


class ReviewStateError(DomainError):
    pass


def _require_project_access(db, project_id: str, actor: User) -> None:
    membership = ProjectRepository(db).get_membership(project_id, actor.id)
    if membership is None and actor.company_role not in {"owner", "admin"}:
        raise PermissionDenied()


def _demand_with_access(db, demand_id: str, actor: User):
    demand = DemandRepository(db).get_by_id(demand_id)
    if demand is None or demand.company_id != actor.company_id:
        raise NotFound()
    _require_project_access(db, demand.project_id, actor)
    return demand


def start_review(actor: User, demand_id: str) -> dict:
    with SessionLocal() as db:
        demand = _demand_with_access(db, demand_id, actor)
        if demand.status != DemandStatus.reviewed.value:
            raise ReviewStateError(f"demanda não está reviewed (status: {demand.status})")

        demand.status = DemandStatus.in_review.value
        history = list(demand.status_history or [])
        history.append(DemandStatus.in_review.value)
        demand.status_history = history

        # auto-inicia preview se não rodando
        if not demand.preview or demand.preview.get("status") != "running":
            from app.preview.local import LocalPreviewProvider

            demand.preview = LocalPreviewProvider().start(demand_id)

        demand.review = {"status": "in_review", "verdict": demand.review_verdict or ""}
        db.commit()
        return demand.review


def approve_review(actor: User, demand_id: str) -> dict:
    with SessionLocal() as db:
        demand = _demand_with_access(db, demand_id, actor)
        if demand.status != DemandStatus.in_review.value:
            raise ReviewStateError(f"demanda não está in_review (status: {demand.status})")
        results = list(demand.test_results or [])
        if not results or any(r.get("status") != "ok" for r in results):
            raise ReviewStateError("testes não estão verdes")

        dependency_ids = list(demand.depends_on or [])
        if dependency_ids:
            repo = DemandRepository(db)
            missing = [
                dep_id
                for dep_id in dependency_ids
                if (dep := repo.get_by_id(dep_id)) is None
                or dep.status != DemandStatus.approved.value
            ]
            if missing:
                raise ReviewStateError(
                    f"dependências não aprovadas: {', '.join(missing)}"
                )

        project = ProjectRepository(db).get_by_id(demand.project_id)
        if project is None or project.company_id != demand.company_id:
            raise NotFound()
        config = ProjectRepository(db).ensure_config(project.id)
        merge_policy = config.merge_policy or "manual"

        demand.status = DemandStatus.approved.value
        history = list(demand.status_history or [])
        history.append(DemandStatus.approved.value)
        demand.status_history = history

        review = dict(demand.review or {})
        review.update({"status": "approved", "verdict": demand.review_verdict or ""})
        if merge_policy == "auto":
            review["merge_result"] = _merge_pr(demand)
        else:
            review["merge_result"] = "manual"
        demand.review = review
        _stop_preview_if_running(demand)
        db.commit()
        return review


def reject_review(actor: User, demand_id: str, feedback: str) -> dict:
    with SessionLocal() as db:
        demand = _demand_with_access(db, demand_id, actor)
        if demand.status != DemandStatus.in_review.value:
            raise ReviewStateError(f"demanda não está in_review (status: {demand.status})")

        demand.status = DemandStatus.rejected.value
        history = list(demand.status_history or [])
        history.append(DemandStatus.rejected.value)
        demand.status_history = history

        review = dict(demand.review or {})
        review.update({"status": "rejected", "verdict": "rejected", "feedback": feedback})
        demand.review = review
        _close_pr(demand)
        _stop_preview_if_running(demand)
        db.commit()
        return review


def _close_pr(demand) -> None:
    """Fecha o PR e apaga a branch ao rejeitar."""
    url = (demand.pr or {}).get("url")
    if not url:
        return
    from app.config.settings import get_settings
    from app.runner.git_ops import get_git_provider

    try:
        get_git_provider(get_settings()).close_pull_request(url)
    except Exception:  # noqa: BLE001 — provider local/rede
        pass


def _stop_preview_if_running(demand) -> None:
    """Encerra o preview (se ativo) ao concluir a revisão humana."""
    preview = dict(demand.preview or {})
    if preview.get("status") != "running":
        return
    from app.preview.local import LocalPreviewProvider

    info = LocalPreviewProvider().stop(demand.id)
    preview["status"] = info["status"]
    demand.preview = preview


def _merge_pr(demand) -> str:
    """Merge do PR quando a política é auto (GitHub real; local simula)."""
    url = (demand.pr or {}).get("url")
    if not url:
        return "auto"

    from app.config.settings import get_settings
    from app.runner.git_ops import get_git_provider

    provider = get_git_provider(get_settings())
    merge = getattr(provider, "merge_pull_request", None)
    if merge is None:
        return "auto"
    try:
        result = merge(url)
    except Exception:  # noqa: BLE001 — provedor local/não suportado ou falha de rede
        return "auto"
    return "merged" if result.get("merged") else "auto"