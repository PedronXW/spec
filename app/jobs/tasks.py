"""Tasks Celery — execução da esteira de demandas."""

from app.db.session import SessionLocal
from app.domain.enums import DemandStatus, JobStatus
from app.jobs.celery_app import celery_app
from app.repositories.demand import DemandRepository, JobRepository


@celery_app.task(name="demands.start_demand", bind=True)
def start_demand_task(self, demand_id: str, job_id: str) -> dict:
    """Stub da esteira: marca o job e avança a demanda (esteira completa é S005)."""
    try:
        with SessionLocal() as db:
            JobRepository(db).set_status(job_id, JobStatus.running.value)
            DemandRepository(db).set_status(demand_id, DemandStatus.queued.value)
            db.commit()

        # S005: aqui entraria a execução do grafo LangGraph.
        # Stub: avança a demanda para 'classified' e conclui o job.
        with SessionLocal() as db:
            DemandRepository(db).set_status(demand_id, DemandStatus.classified.value)
            JobRepository(db).set_status(job_id, JobStatus.completed.value)
            db.commit()

        return {"demand_id": demand_id, "status": "completed"}
    except Exception as exc:  # noqa: BLE001
        with SessionLocal() as db:
            JobRepository(db).set_status(
                job_id, JobStatus.failed.value, error=str(exc)
            )
            db.commit()
        raise