"""Providers externos de LLM: Ollama, OpenRouter/OpenAI e Bedrock."""

import json
from dataclasses import dataclass
from typing import Any, Protocol, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import Settings

T = TypeVar("T", bound=BaseModel)


class ProviderError(Exception):
    pass


@dataclass
class ProviderResult:
    data: BaseModel
    model: str
    input_tokens: int = 0
    output_tokens: int = 0


class LLMProvider(Protocol):
    def structured_output(
        self, schema: type[T], prompt: str, model: str
    ) -> ProviderResult: ...


class OllamaProvider:
    def __init__(self, settings: Settings, temperature: float | None = None) -> None:
        self.settings = settings
        self.temperature = temperature

    def structured_output(self, schema: type[T], prompt: str, model: str) -> ProviderResult:
        from app.repositories.external.llm_client import LLMService

        data = LLMService(settings=self.settings, temperature=self.temperature).structured_output(
            schema, prompt
        )
        return ProviderResult(data=data, model=model or self.settings.llm_model)


class OpenAICompatibleProvider:
    def __init__(
        self,
        settings: Settings,
        *,
        base_url: str,
        api_key: str,
        name: str,
        client: httpx.Client | None = None,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.settings = settings
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.name = name
        self.client = client
        self.extra_headers = extra_headers or {}

    def structured_output(self, schema: type[T], prompt: str, model: str) -> ProviderResult:
        if not self.api_key:
            raise ProviderError(f"{self.name}: api key não configurada")
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "schema": schema.model_json_schema(),
                    "strict": True,
                },
            },
            "max_tokens": self.settings.llm_max_output_tokens,
        }
        headers = {"Authorization": f"Bearer {self.api_key}", **self.extra_headers}
        try:
            if self.client is not None:
                response = self.client.post(
                    f"{self.base_url}/chat/completions", headers=headers, json=payload
                )
            else:
                response = httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=self.settings.llm_timeout_seconds,
                )
        except httpx.HTTPError as exc:
            raise ProviderError(f"{self.name}: falha de rede ({type(exc).__name__})") from exc

        if response.status_code >= 400:
            raise ProviderError(f"{self.name}: provider respondeu {response.status_code}")
        try:
            body = response.json()
            content = body["choices"][0]["message"]["content"]
            data = schema.model_validate(json.loads(content))
        except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValidationError) as exc:
            raise ProviderError(f"{self.name}: resposta inválida ({type(exc).__name__})") from exc
        usage = body.get("usage") or {}
        return ProviderResult(
            data=data,
            model=str(body.get("model") or model),
            input_tokens=int(usage.get("prompt_tokens") or 0),
            output_tokens=int(usage.get("completion_tokens") or 0),
        )


class BedrockProvider:
    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        self.client = client

    def _client(self) -> Any:
        if self.client is not None:
            return self.client
        if not self.settings.bedrock_region:
            raise ProviderError("bedrock: bedrock_region não configurado")
        try:
            import boto3
        except ImportError as exc:
            raise ProviderError("bedrock: boto3 não instalado") from exc
        self.client = boto3.client(
            "bedrock-runtime", region_name=self.settings.bedrock_region
        )
        return self.client

    def structured_output(self, schema: type[T], prompt: str, model: str) -> ProviderResult:
        client = self._client()
        try:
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
            data = schema.model_validate(tool_use["input"])
        except (KeyError, IndexError, TypeError, ValidationError) as exc:
            raise ProviderError(f"bedrock: resposta inválida ({type(exc).__name__})") from exc
        usage = response.get("usage") or {}
        return ProviderResult(
            data=data,
            model=str(model or self.settings.bedrock_model),
            input_tokens=int(usage.get("inputTokens") or 0),
            output_tokens=int(usage.get("outputTokens") or 0),
        )
