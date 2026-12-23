"""Repositório de demandas."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Demand, Job
from app.domain.enums import DemandStatus, JobStatus


class DemandRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, demand_id: str) -> Demand | None:
        return self.db.get(Demand, demand_id)

    def list_by_project(self, project_id: str) -> list[Demand]:
        return list(
            self.db.scalars(
                select(Demand).where(Demand.project_id == project_id).order_by(Demand.created_at.desc())
            ).all()
        )

    def create(
        self,
        company_id: str,
        project_id: str,
        title: str,
        description: str,
        target_files: list[str] | None = None,
        kind: str = "code",
        depends_on: list[str] | None = None,
    ) -> Demand:
        demand = Demand(
            company_id=company_id,
            project_id=project_id,
            title=title,
            description=description,
            target_files=list(target_files or []),
            kind=kind,
            depends_on=list(depends_on or []),
            status=DemandStatus.created.value,
        )
        self.db.add(demand)
        self.db.flush()
        return demand

    def set_status(self, demand_id: str, status: str) -> Demand | None:
        demand = self.get_by_id(demand_id)
        if demand is not None:
            demand.status = status
        return demand


class JobRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, demand_id: str) -> Job:
        job = Job(demand_id=demand_id, status=JobStatus.queued.value)
        self.db.add(job)
        self.db.flush()
        return job

    def get_latest(self, demand_id: str) -> Job | None:
        return self.db.scalar(
            select(Job)
            .where(Job.demand_id == demand_id)
            .order_by(Job.created_at.desc(), Job.id.desc())
        )

    def set_status(self, job_id: str, status: str, error: str | None = None) -> Job | None:
        job = self.db.get(Job, job_id)
        if job is not None:
            job.status = status
            job.error = error
        return job