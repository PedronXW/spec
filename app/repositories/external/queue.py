"""Repositório externo de fila (Celery)."""

from app.jobs.tasks import start_demand_task


class QueueRepository:
    def enqueue_demand(self, demand_id: str, job_id: str) -> None:
        start_demand_task.delay(demand_id, job_id)
