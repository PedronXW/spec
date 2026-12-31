"""Repositório externo de preview environment."""

from app.repositories.external.preview_local import LocalPreviewProvider


class PreviewRepository:
    def __init__(self) -> None:
        self.provider = LocalPreviewProvider()

    def start(self, demand_id: str) -> dict:
        return self.provider.start(demand_id)

    def stop(self, demand_id: str) -> dict:
        return self.provider.stop(demand_id)
