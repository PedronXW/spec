"""Tasks Celery — execução da esteira de demandas."""

from app.db.uow import UnitOfWork
from app.domain.enums import DemandStatus, JobStatus
from app.jobs.celery_app import celery_app
from app.services.pipeline import PipelineService


@celery_app.task(name="demands.start_demand", bind=True)
def start_demand_task(self, demand_id: str, job_id: str) -> dict:
    """Dispara a esteira LangGraph via PipelineService."""
    try:
        with UnitOfWork() as uow:
            uow.jobs.set_status(job_id, JobStatus.running.value)
            demand = uow.demands.get_by_id(demand_id)
            if demand is not None:
                demand.status = DemandStatus.queued.value
                history = list(demand.status_history or [])
                history.append(DemandStatus.queued.value)
                demand.status_history = history
            uow.commit()

        with UnitOfWork() as uow:
            result = PipelineService().run(demand_id, uow.db)

        with UnitOfWork() as uow:
            uow.jobs.set_status(job_id, JobStatus.completed.value)
            uow.commit()

        return {"demand_id": demand_id, "status": result.get("status", DemandStatus.analyzed.value)}
    except Exception as exc:  # noqa: BLE001
        with UnitOfWork() as uow:
            uow.jobs.set_status(job_id, JobStatus.failed.value, error=str(exc))
            uow.commit()
        raise
