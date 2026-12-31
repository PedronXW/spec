"""Preview provider local (v1: URL simulada + token; sem Docker real)."""

import uuid

from app.repositories.external.preview_base import PreviewProvider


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