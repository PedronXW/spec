"""Abstração de preview environment."""

from abc import ABC, abstractmethod


class PreviewProvider(ABC):
    """Interface de preview: start, stop, status."""

    @abstractmethod
    def start(self, demand_id: str) -> dict:
        """Inicia o preview e retorna {url, token, status}."""

    @abstractmethod
    def stop(self, demand_id: str) -> dict:
        """Encerra o preview e retorna {status}."""