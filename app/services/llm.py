"""Service de LLM: fachada sobre o repositório externo."""

from typing import TypeVar

from pydantic import BaseModel

from app.config import Settings
from app.repositories.external.llm import LLMRepository
from app.repositories.external.llm_client import LLMUnavailableError

T = TypeVar("T", bound=BaseModel)


class LLMService:
    def __init__(
        self,
        settings: Settings | None = None,
        temperature: float | None = None,
    ) -> None:
        self._repo = LLMRepository(settings=settings, temperature=temperature)
        self.settings = self._repo.settings

    def structured_output(
        self,
        schema: type[T],
        prompt: str,
        *,
        stage: str = "default",
        model: str | None = None,
    ) -> T:
        return self._repo.structured_output(
            schema, prompt, stage=stage, model=model
        )


__all__ = ["LLMService", "LLMUnavailableError"]
