"""Repositório externo de LLM."""

from typing import TypeVar

from pydantic import BaseModel

from app.config import Settings

T = TypeVar("T", bound=BaseModel)


class LLMRepository:
    def __init__(
        self, settings: Settings | None = None, temperature: float | None = None
    ) -> None:
        from app.repositories.external.llm_client import LLMService

        self._client = LLMService(settings=settings, temperature=temperature)

    def structured_output(self, schema: type[T], prompt: str) -> T:
        return self._client.structured_output(schema, prompt)
