"""Serviço de demandas."""

from app.db.models import User
from app.db.session import SessionLocal
from app.domain.enums import DemandStatus
from app.jobs.tasks import start_demand_task
from app.repositories.demand import DemandRepository, JobRepository
from app.repositories.project import ProjectRepository
from app.services.rbac import NotFound, PermissionDenied, get_project_or_404

_TERMINAL_STATUSES = {DemandStatus.approved.value, DemandStatus.rejected.value}


class DependencyBlocked(Exception):
    """Demanda bloqueada porque dependências não foram aprovadas."""


class SpecApprovalError(Exception):
    """Demanda não está aguardando aprovação de spec."""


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
    depends_on: list[str] | None = None,
) -> dict:
    with SessionLocal() as db:
        project = get_project_or_404(db, project_id)
        if project.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, project_id, actor)

        dependency_ids = list(depends_on or [])
        repo = DemandRepository(db)
        for dep_id in dependency_ids:
            dep = repo.get_by_id(dep_id)
            if dep is None or dep.project_id != project_id or dep.company_id != actor.company_id:
                raise NotFound()

        demand = repo.create(
            actor.company_id,
            project_id,
            title,
            description,
            target_files=target_files,
            kind=kind,
            depends_on=dependency_ids,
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
                reason = f"dependências não aprovadas: {', '.join(missing)}"
                demand.status = DemandStatus.blocked.value
                demand.blocked_reason = reason
                history = list(demand.status_history or [])
                history.append(DemandStatus.blocked.value)
                demand.status_history = history
                db.commit()
                raise DependencyBlocked(reason)
        demand.blocked_reason = ""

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


def approve_spec(actor: User, demand_id: str) -> dict:
    """Aprovação humana da spec: libera a esteira e re-enfileira a partir da análise."""
    with SessionLocal() as db:
        demand = DemandRepository(db).get_by_id(demand_id)
        if demand is None or demand.company_id != actor.company_id:
            raise NotFound()
        _require_project_access(db, demand.project_id, actor)
        if demand.status != DemandStatus.spec_ready.value:
            raise SpecApprovalError("demanda não está aguardando aprovação da spec")
        if not demand.spec or not demand.acceptance_criteria:
            raise SpecApprovalError("spec ausente para aprovação")

        demand.spec_approved = True
        demand.blocked_reason = ""
        job = JobRepository(db).create(demand_id)
        db.commit()
        job_id = job.id

    start_demand_task.delay(demand_id, job_id)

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
        "depends_on": list(demand.depends_on or []),
        "blocked_reason": demand.blocked_reason or "",
        "spec": demand.spec or {},
        "spec_approved": bool(demand.spec_approved),
        "test_seal": demand.test_seal or "",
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