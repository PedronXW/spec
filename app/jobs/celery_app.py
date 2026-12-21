"""Aplicação Celery."""

from typing import Any

from celery import Celery
from celery.signals import worker_process_init, worker_process_shutdown

from app.config.settings import get_settings
from app.integrations.telemetry import setup_telemetry, shutdown_telemetry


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


@worker_process_init.connect
def _init_worker_telemetry(**_kwargs: Any) -> None:
    """Inicializa OTel no processo filho (após o fork do pool prefork)."""
    setup_telemetry(instrument_celery=True)


@worker_process_shutdown.connect
def _shutdown_worker_telemetry(**_kwargs: Any) -> None:
    """Faz flush/shutdown dos spans ao encerrar o processo filho."""
    shutdown_telemetry()
