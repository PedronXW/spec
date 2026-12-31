"""Serviço de preview environment."""

from sqlalchemy.orm import Session

from app.db.models import User
from app.repositories.demand import DemandRepository
from app.repositories.external.preview import PreviewRepository
from app.services.rbac import NotFound, require_project_access

PREVIEW_ALLOWED_STATUSES = {"pr_ready", "reviewed", "in_review"}


class PreviewNotAllowed(Exception):
    pass


def _demand_with_access(db: Session, demand_id: str, actor: User):
    demand = DemandRepository(db).get_by_id(demand_id)
    if demand is None or demand.company_id != actor.company_id:
        raise NotFound()
    require_project_access(db, demand.project_id, actor)
    return demand


def start_preview(db: Session, actor: User, demand_id: str) -> dict:
    demand = _demand_with_access(db, demand_id, actor)
    if demand.status not in PREVIEW_ALLOWED_STATUSES:
        raise PreviewNotAllowed(f"demanda não está em estado de preview (status: {demand.status})")
    if demand.preview and demand.preview.get("status") == "running":
        raise PreviewNotAllowed("preview já está rodando")

    info = PreviewRepository().start(demand_id)
    demand.preview = info
    db.commit()
    return info


def stop_preview(db: Session, actor: User, demand_id: str) -> dict:
    demand = _demand_with_access(db, demand_id, actor)
    if not demand.preview or demand.preview.get("status") != "running":
        raise PreviewNotAllowed("preview não está rodando")

    info = PreviewRepository().stop(demand_id)
    demand.preview = {**demand.preview, "status": info["status"]}
    db.commit()
    return demand.preview
