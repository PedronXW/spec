"""Serviço de LLM (agnóstico, default Ollama)."""

from typing import TypeVar

from langchain_ollama import ChatOllama
from pydantic import BaseModel, ValidationError

from app.config.settings import Settings

T = TypeVar("T", bound=BaseModel)

MAX_OUTPUT_TOKENS = 1500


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
                num_predict=MAX_OUTPUT_TOKENS,
            )
        return self._model

    def structured_output(self, schema: type[T], prompt: str) -> T:
        """Executa o LLM e retorna o resultado validado contra o schema Pydantic.

        Usa json_mode (mais robusto com Ollama que function-calling, que pode
        entrar em loop de geração). Fallback para function-calling se falhar.
        """
        if self.settings.llm_provider == "fake":
            raise LLMUnavailableError("provider 'fake' deve ser mockado nos testes")

        model = self._chat()
        try:
            structured = model.with_structured_output(schema, method="json_mode")
            result = structured.invoke(prompt)
            return schema.model_validate(result)  # type: ignore[no-any-return]
        except (ValidationError, ValueError):
            # fallback: function-calling (json_mode falhou de validar)
            structured = model.with_structured_output(schema)
            result = structured.invoke(prompt)
            return schema.model_validate(result)  # type: ignore[no-any-return]