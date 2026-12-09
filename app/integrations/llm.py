"""Serviço de LLM (agnóstico, default Ollama)."""

from typing import TypeVar

from langchain_ollama import ChatOllama
from pydantic import BaseModel

from app.config.settings import Settings

T = TypeVar("T", bound=BaseModel)


class LLMUnavailableError(Exception):
    """LLM indisponível (provider não configurado, erro de conexão, etc.)."""


class LLMService:
    """Wrapper agnóstico sobre o LLM com structured output via Pydantic."""

    def __init__(self, settings: Settings | None = None) -> None:
        from app.config.settings import get_settings

        self.settings = settings or get_settings()
        self._model: ChatOllama | None = None

    def _chat(self) -> ChatOllama:
        if self._model is None:
            self._model = ChatOllama(
                base_url=self.settings.llm_base_url,
                model=self.settings.llm_model,
                temperature=0,
                timeout=120,
            )
        return self._model

    def structured_output(self, schema: type[T], prompt: str) -> T:
        """Executa o LLM e retorna o resultado validado contra o schema Pydantic."""
        if self.settings.llm_provider == "fake":
            raise LLMUnavailableError("provider 'fake' deve ser mockado nos testes")

        model = self._chat()
        structured = model.with_structured_output(schema)
        return schema.model_validate(structured.invoke(prompt))  # type: ignore[no-any-return]