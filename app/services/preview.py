"""Serviço de preview environment."""

from app.db.models import User
from app.db.session import SessionLocal
from app.preview.local import LocalPreviewProvider
from app.repositories.demand import DemandRepository
from app.repositories.project import ProjectRepository
from app.services.rbac import NotFound, PermissionDenied

PREVIEW_ALLOWED_STATUSES = {"pr_ready", "reviewed", "in_review"}


class PreviewNotAllowed(Exception):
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


def start_preview(actor: User, demand_id: str) -> dict:
    with SessionLocal() as db:
        demand = _demand_with_access(db, demand_id, actor)
        if demand.status not in PREVIEW_ALLOWED_STATUSES:
            raise PreviewNotAllowed(f"demanda não está em estado de preview (status: {demand.status})")
        if demand.preview and demand.preview.get("status") == "running":
            raise PreviewNotAllowed("preview já está rodando")

        info = LocalPreviewProvider().start(demand_id)
        demand.preview = info
        db.commit()
        return info


def stop_preview(actor: User, demand_id: str) -> dict:
    with SessionLocal() as db:
        demand = _demand_with_access(db, demand_id, actor)
        if not demand.preview or demand.preview.get("status") != "running":
            raise PreviewNotAllowed("preview não está rodando")

        info = LocalPreviewProvider().stop(demand_id)
        demand.preview = {**demand.preview, "status": info["status"]}
        db.commit()
        return demand.preview