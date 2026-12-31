"""Model gateway: provider routing, fallback and usage accounting."""

import json
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings


class ProviderError(Exception):
    pass


class GatewayError(Exception):
    def __init__(self, message: str, attempts: list["Usage"] | None = None) -> None:
        super().__init__(message)
        self.attempts = attempts or []


@dataclass
class Usage:
    stage: str
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    success: bool = False
    error: str = ""


@dataclass
class GatewayResult:
    data: BaseModel
    provider: str
    model: str
    usage: list[Usage] = field(default_factory=list)


class Provider(Protocol):
    def structured_output(
        self, schema: type[BaseModel], prompt: str, model: str
    ) -> tuple[Any, dict]: ...


class OllamaProvider:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def structured_output(self, schema, prompt, model):
        from app.repositories.external.llm_client import LLMService

        data = LLMService().structured_output(schema, prompt)
        return data, {"model": self.settings.llm_model}


class OpenAICompatibleProvider:
    def __init__(self, settings: Settings, base_url: str, api_key: str) -> None:
        self.settings = settings
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    def structured_output(self, schema, prompt, model):
        if not self.api_key:
            raise ProviderError("api key não configurada")
        response = httpx.post(
            f"{self.base_url}/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.__name__,
                        "schema": schema.model_json_schema(),
                    },
                },
                "max_tokens": self.settings.llm_max_output_tokens,
            },
            timeout=self.settings.llm_timeout_seconds,
        )
        if response.status_code >= 400:
            raise ProviderError(f"provider respondeu {response.status_code}")
        body = response.json()
        content = body["choices"][0]["message"]["content"]
        usage = body.get("usage") or {}
        return schema.model_validate(json.loads(content)), usage


class BedrockProvider:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def structured_output(self, schema, prompt, model):
        if not self.settings.bedrock_region:
            raise ProviderError("bedrock_region não configurado")
        try:
            import boto3
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise ProviderError("boto3 não instalado") from exc
        client = boto3.client("bedrock-runtime", region_name=self.settings.bedrock_region)
        response = client.converse(
            modelId=model or self.settings.bedrock_model,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            toolConfig={
                "tools": [
                    {
                        "toolSpec": {
                            "name": schema.__name__,
                            "inputSchema": {"json": schema.model_json_schema()},
                        }
                    }
                ],
                "toolChoice": {"tool": {"name": schema.__name__}},
            },
        )
        tool_use = response["output"]["message"]["content"][0]["toolUse"]
        usage = response.get("usage") or {}
        return schema.model_validate(tool_use["input"]), usage


def _default_providers(settings: Settings) -> dict[str, Provider]:
    return {
        "ollama": OllamaProvider(settings),
        "openrouter": OpenAICompatibleProvider(
            settings, "https://openrouter.ai/api/v1", settings.openrouter_api_key
        ),
        "openai": OpenAICompatibleProvider(
            settings, "https://api.openai.com/v1", settings.openai_api_key
        ),
        "bedrock": BedrockProvider(settings),
    }


class ModelGateway:
    def __init__(
        self, settings: Settings, providers: dict[str, Provider] | None = None
    ) -> None:
        self.settings = settings
        self.providers = providers if providers is not None else _default_providers(settings)

    def _model_for(self, stage: str) -> str:
        override = getattr(self.settings, f"llm_model_{stage}", "")
        return override or self.settings.llm_model

    def _chain(self) -> list[str]:
        fallback = [
            item.strip()
            for item in self.settings.llm_fallback_providers.split(",")
            if item.strip()
        ]
        chain = [self.settings.llm_provider, *fallback]
        return list(dict.fromkeys(chain))

    def structured_output(
        self,
        schema: type[BaseModel],
        prompt: str,
        *,
        stage: str = "default",
        model: str | None = None,
    ) -> GatewayResult:
        chosen_model = model or self._model_for(stage)
        attempts: list[Usage] = []
        primary = self.settings.llm_provider
        for name in self._chain():
            start = time.perf_counter()
            provider = self.providers.get(name)
            if provider is None:
                attempts.append(
                    Usage(
                        stage=stage,
                        provider=name,
                        model=chosen_model,
                        success=False,
                        error="provider desconhecido",
                    )
                )
                if name == primary:
                    raise GatewayError(
                        f"provider desconhecido: {name}", attempts
                    )
                continue
            try:
                data, meta = provider.structured_output(schema, prompt, chosen_model)
                validated = schema.model_validate(data)
                attempts.append(
                    Usage(
                        stage=stage,
                        provider=name,
                        model=str(meta.get("model", chosen_model)),
                        input_tokens=int(meta.get("input_tokens", 0) or 0),
                        output_tokens=int(meta.get("output_tokens", 0) or 0),
                        latency_ms=int((time.perf_counter() - start) * 1000),
                        success=True,
                    )
                )
                return GatewayResult(
                    data=validated,
                    provider=name,
                    model=str(meta.get("model", chosen_model)),
                    usage=attempts,
                )
            except (ProviderError, ValidationError, KeyError, ValueError) as exc:
                attempts.append(
                    Usage(
                        stage=stage,
                        provider=name,
                        model=chosen_model,
                        latency_ms=int((time.perf_counter() - start) * 1000),
                        success=False,
                        error=str(exc),
                    )
                )
                continue

        raise GatewayError("todos os provedores falharam", attempts)
