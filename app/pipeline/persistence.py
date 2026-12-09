"""Persistência de transições de estado da demanda nos nós."""

from app.db.session import SessionLocal
from app.repositories.demand import DemandRepository


def persist_status(demand_id: str, status: str, **fields) -> None:
    """Persiste um novo status (e campos opcionais) na demanda, registrando no histórico."""
    with SessionLocal() as db:
        demand = DemandRepository(db).get_by_id(demand_id)
        if demand is None:
            return
        for key, value in fields.items():
            setattr(demand, key, value)
        demand.status = status
        history = list(demand.status_history or [])
        history.append(status)
        demand.status_history = history
        db.commit()