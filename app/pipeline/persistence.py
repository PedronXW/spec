"""Compatibilidade: persistência de status delegada ao service."""

from app.services.pipeline_data import update_status


def persist_status(demand_id: str, status: str, **fields) -> None:
    update_status(demand_id, status, **fields)
