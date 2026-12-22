"""Serviço de demandas."""

from app.db.models import User
from app.db.session import SessionLocal
from app.domain.enums import DemandStatus
from app.jobs.tasks import start_demand_task
from app.repositories.demand import DemandRepository, JobRepository
from app.repositories.project import ProjectRepository
from app.services.rbac import NotFound, PermissionDenied, get_project_or_404

_TERMINAL_STATUSES = {DemandStatus.approved.value, DemandStatus.rejected.value}


def _require_project_access(db, project_id: str, actor: User) -> None:
    membership = ProjectRepository(db).get_membership(project_id, actor.id)
    if membership is None and actor.company_role not in {"owner", "admin"}:
        raise PermissionDenied()


def create_demand(
    actor: User,
    project_id: str,
    title: str,
    description: str,
    target_files: list[str] | None = None,
    kind: str = "code",
) -> dict:
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, project_id, actor)

        demand = DemandRepository(db).create(
            actor.company_id,
            project_id,
            title,
            description,
            target_files=target_files,
            kind=kind,
        )
        db.commit()
        return _demand_out(demand)


def start_demand(actor: User, demand_id: str) -> dict:
    with SessionLocal() as db:
        demand = DemandRepository(db).get_by_id(demand_id)
        if demand is None or demand.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, demand.project_id, actor)
        if demand.status in _TERMINAL_STATUSES:
            raise PermissionDenied("demanda já finalizada")

        job = JobRepository(db).create(demand_id)
        db.commit()
        job_id = job.id

    # enfileira a task (eager nos testes, Redis em runtime)
    start_demand_task.delay(demand_id, job_id)

    # relê o status real do job após o dispatch
    with SessionLocal() as db:
        latest = JobRepository(db).get_latest(demand_id)
        status = latest.status if latest else "queued"

    return {
        "id": job_id,
        "demand_id": demand_id,
        "status": status,
    }


def get_demand(actor: User, demand_id: str) -> dict:
    with SessionLocal() as db:
        demand = DemandRepository(db).get_by_id(demand_id)
        if demand is None or demand.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, demand.project_id, actor)
        job = JobRepository(db).get_latest(demand_id)
        return {
            **_demand_out(demand),
            "latest_job": {
                "id": job.id,
                "demand_id": job.demand_id,
                "status": job.status,
                "error": job.error,
            }
            if job
            else None,
        }


def list_demands(actor: User, project_id: str) -> list[dict]:
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, project_id, actor)
        demands = DemandRepository(db).list_by_project(project_id)
        return [_demand_out(d) for d in demands]


def _demand_out(demand) -> dict:
    return {
        "id": demand.id,
        "company_id": demand.company_id,
        "project_id": demand.project_id,
        "title": demand.title,
        "description": demand.description,
        "target_files": list(demand.target_files or []),
        "kind": demand.kind or "code",
        "status": demand.status,
        "sector": demand.sector,
        "classification": dict(demand.classification or {}),
        "knowledge": dict(demand.knowledge or {}),
        "plan": demand.plan or "",
        "acceptance_criteria": list(demand.acceptance_criteria or []),
        "implementation": dict(demand.implementation or {}),
        "tests": dict(demand.tests or {}),
        "test_results": list(demand.test_results or []),
        "pr": dict(demand.pr or {}),
        "review_results": list(demand.review_results or []),
        "review_verdict": demand.review_verdict or "",
        "preview": dict(demand.preview or {}),
        "review": dict(demand.review or {}),
        "status_history": list(demand.status_history or []),
        "created_at": demand.created_at.isoformat() if demand.created_at else None,
    }