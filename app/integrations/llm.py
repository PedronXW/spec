"""Serviço de LLM (agnóstico, default Ollama)."""

import logging
from typing import Any, TypeVar

from langchain_ollama import ChatOllama
from pydantic import BaseModel

from app.config.settings import Settings
from app.integrations.telemetry import ensure_langfuse_client

T = TypeVar("T", bound=BaseModel)

logger = logging.getLogger(__name__)


class LLMUnavailableError(Exception):
    """LLM indisponível (provider não configurado, erro de conexão, etc.)."""


class LLMService:
    """Wrapper agnóstico sobre o LLM com structured output via Pydantic."""

    def __init__(
        self,
        settings: Settings | None = None,
        temperature: float | None = None,
    ) -> None:
        from app.config.settings import get_settings

        self.settings = settings or get_settings()
        self._temperature = temperature
        self._model: ChatOllama | None = None
        self._callbacks_cache: list[Any] | None = None

    def _chat(self) -> ChatOllama:
        if self._model is None:
            self._model = ChatOllama(
                base_url=self.settings.llm_base_url,
                model=self.settings.llm_model,
                temperature=self._temperature if self._temperature is not None else 0,
                timeout=120,
                num_predict=self.settings.llm_max_output_tokens,
            )
        return self._model

    def _callbacks(self) -> list[Any]:
        """Retorna o callback do Langfuse para monitorar as chamadas de LLM."""
        if self._callbacks_cache is not None:
            return self._callbacks_cache
        if not self.settings.telemetry_enabled:
            self._callbacks_cache = []
            return self._callbacks_cache
        if not (self.settings.langfuse_public_key and self.settings.langfuse_secret_key):
            self._callbacks_cache = []
            return self._callbacks_cache
        try:
            from langfuse.langchain import CallbackHandler

            if ensure_langfuse_client(self.settings) is None:
                # Não cacheia vazio: permite retry se o client ficar disponível.
                return []
            self._callbacks_cache = [
                CallbackHandler(public_key=self.settings.langfuse_public_key)
            ]
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "Falha ao criar CallbackHandler do Langfuse (%s)",
                type(exc).__name__,
            )
            self._callbacks_cache = []
        return self._callbacks_cache

    def _invoke(self, runnable: Any, prompt: str) -> Any:
        callbacks = self._callbacks()
        if callbacks:
            return runnable.invoke(prompt, config={"callbacks": callbacks})
        return runnable.invoke(prompt)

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
            result = self._invoke(structured, prompt)
            return schema.model_validate(result)  # type: ignore[no-any-return]
        except Exception:  # noqa: BLE001 — json_mode pode falhar no parser/validação
            pass
        try:
            # fallback: function-calling
            structured = model.with_structured_output(schema)
            result = self._invoke(structured, prompt)
            return schema.model_validate(result)  # type: ignore[no-any-return]
        except Exception as exc:  # noqa: BLE001 — sinaliza indisponibilidade p/ fallback
            raise LLMUnavailableError(
                f"saída do LLM inválida/indisponível: {type(exc).__name__}"
            ) from exc
