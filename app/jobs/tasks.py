"""Tasks Celery — execução da esteira de demandas."""

from app.db.session import SessionLocal
from app.domain.enums import DemandStatus, JobStatus
from app.jobs.celery_app import celery_app
from app.repositories.demand import DemandRepository, JobRepository
from app.services.pipeline import PipelineService


@celery_app.task(name="demands.start_demand", bind=True)
def start_demand_task(self, demand_id: str, job_id: str) -> dict:
    """Dispara a esteira LangGraph via PipelineService."""
    try:
        with SessionLocal() as db:
            JobRepository(db).set_status(job_id, JobStatus.running.value)
            demand = DemandRepository(db).get_by_id(demand_id)
            if demand is not None:
                demand.status = DemandStatus.queued.value
                history = list(demand.status_history or [])
                history.append(DemandStatus.queued.value)
                demand.status_history = history
            db.commit()

        result = PipelineService().run(demand_id)

        with SessionLocal() as db:
            JobRepository(db).set_status(job_id, JobStatus.completed.value)
            db.commit()

        return {"demand_id": demand_id, "status": result.get("status", DemandStatus.knowledge_ready.value)}
    except Exception as exc:  # noqa: BLE001
        with SessionLocal() as db:
            JobRepository(db).set_status(job_id, JobStatus.failed.value, error=str(exc))
            db.commit()
        raise