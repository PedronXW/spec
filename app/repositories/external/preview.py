"""Repositório externo de preview environment (local simulado)."""

import uuid
from abc import ABC, abstractmethod


class PreviewProvider(ABC):
    @abstractmethod
    def start(self, demand_id: str) -> dict: ...

    @abstractmethod
    def stop(self, demand_id: str) -> dict: ...


class LocalPreviewProvider(PreviewProvider):
    """Gera uma URL simulada + token por demanda (sem subir infra real)."""

    def start(self, demand_id: str) -> dict:
        token = uuid.uuid4().hex
        return {
            "url": f"local://preview/{demand_id}?token={token}",
            "token": token,
            "status": "running",
        }

    def stop(self, demand_id: str) -> dict:
        return {"status": "stopped"}


class PreviewRepository:
    def __init__(self) -> None:
        self.provider = LocalPreviewProvider()

    def start(self, demand_id: str) -> dict:
        return self.provider.start(demand_id)

    def stop(self, demand_id: str) -> dict:
        return self.provider.stop(demand_id)
