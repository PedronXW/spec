"""Aplicação Celery."""

from celery import Celery

from app.config.settings import get_settings


def build_celery_app() -> Celery:
    settings = get_settings()
    app = Celery(
        "demand_pipeline",
        broker=settings.celery_broker_url,
        backend=settings.celery_result_backend,
        include=["app.jobs.tasks"],
    )
    app.conf.update(
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
    )
    return app


celery_app = build_celery_app()