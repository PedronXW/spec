"""Repositório externo de LLM: providers, fallback e structured output."""

import time
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.repositories.external.llm_client import LLMUnavailableError
from app.repositories.external.llm_providers import (
    BedrockProvider,
    LLMProvider,
    OllamaProvider,
    OpenAICompatibleProvider,
    ProviderError,
)
from app.repositories.external.telemetry import get_tracer

T = TypeVar("T", bound=BaseModel)


@dataclass
class LLMUsage:
    provider: str
    model: str
    latency_ms: int
    success: bool
    error: str = ""


class LLMRepository:
    def __init__(
        self,
        settings: Settings | None = None,
        temperature: float | None = None,
        providers: dict[str, LLMProvider] | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.temperature = temperature
        self.attempts: list[LLMUsage] = []
        self.providers = (
            providers if providers is not None else self._default_providers()
        )

    def _default_providers(self) -> dict[str, LLMProvider]:
        return {
            "ollama": OllamaProvider(self.settings, temperature=self.temperature),
            "openrouter": OpenAICompatibleProvider(
                self.settings,
                base_url="https://openrouter.ai/api/v1",
                api_key=self.settings.openrouter_api_key,
                name="openrouter",
                extra_headers={
                    "HTTP-Referer": "https://github.com/PedronXW/spec",
                    "X-Title": "demand-pipeline",
                },
            ),
            "openai": OpenAICompatibleProvider(
                self.settings,
                base_url="https://api.openai.com/v1",
                api_key=self.settings.openai_api_key,
                name="openai",
            ),
            "bedrock": BedrockProvider(self.settings),
        }

    def _model_for(self, stage: str) -> str:
        override = getattr(self.settings, f"llm_model_{stage}", "")
        return override or self.settings.llm_model

    def _chain(self) -> list[str]:
        fallback = [
            item.strip()
            for item in self.settings.llm_fallback_providers.split(",")
            if item.strip()
        ]
        return list(dict.fromkeys([self.settings.llm_provider, *fallback]))

    def structured_output(
        self,
        schema: type[T],
        prompt: str,
        *,
        stage: str = "default",
        model: str | None = None,
    ) -> T:
        chosen_model = model or self._model_for(stage)
        tracer = get_tracer()
        errors: list[str] = []
        self.attempts = []

        for name in self._chain():
            provider = self.providers.get("ollama" if name == "fake" else name)
            start = time.perf_counter()
            with tracer.start_as_current_span("llm.provider") as span:
                span.set_attribute("llm.provider", name)
                span.set_attribute("llm.model", chosen_model)
                span.set_attribute("llm.stage", stage)
                if provider is None:
                    errors.append(f"{name}: provider desconhecido")
                    span.set_attribute("llm.success", False)
                    self.attempts.append(
                        LLMUsage(name, chosen_model, 0, False, "provider desconhecido")
                    )
                    continue
                try:
                    result = provider.structured_output(schema, prompt, chosen_model)
                    validated = schema.model_validate(result.data)
                    elapsed = int((time.perf_counter() - start) * 1000)
                    span.set_attribute("llm.success", True)
                    span.set_attribute("llm.input_tokens", result.input_tokens)
                    span.set_attribute("llm.output_tokens", result.output_tokens)
                    self.attempts.append(
                        LLMUsage(name, result.model, elapsed, True)
                    )
                    return validated
                except (ProviderError, ValidationError, KeyError, ValueError) as exc:
                    elapsed = int((time.perf_counter() - start) * 1000)
                    span.set_attribute("llm.success", False)
                    span.set_attribute("llm.error", type(exc).__name__)
                    errors.append(f"{name}: {type(exc).__name__}")
                    self.attempts.append(
                        LLMUsage(name, chosen_model, elapsed, False, str(exc))
                    )
                    continue

        detail = "; ".join(errors) or "nenhum provider configurado"
        raise LLMUnavailableError(f"todos os provedores falharam: {detail}")
