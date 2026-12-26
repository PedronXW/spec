"""Importação genérica de demandas via webhook Kanban."""

from dataclasses import dataclass


class KanbanError(Exception):
    pass


@dataclass
class KanbanDemand:
    external_id: str
    title: str
    description: str = ""


def parse_kanban_webhook(payload: dict) -> KanbanDemand:
    external_id = str(payload.get("id") or "").strip()
    title = str(payload.get("title") or "").strip()
    if not external_id or not title:
        raise KanbanError("payload sem id/title")
    return KanbanDemand(
        external_id=external_id,
        title=title,
        description=str(payload.get("description") or ""),
    )
