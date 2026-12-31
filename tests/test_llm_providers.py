"""F-068: providers OpenRouter/OpenAI/Bedrock e fallback."""

import json

import pytest
from pydantic import BaseModel

from app.config import Settings
from app.repositories.external.llm import LLMRepository
from app.repositories.external.llm_client import LLMUnavailableError
from app.repositories.external.llm_providers import (
    BedrockProvider,
    OpenAICompatibleProvider,
    ProviderError,
    ProviderResult,
)


class _Out(BaseModel):
    value: int


def _settings(**overrides) -> Settings:
    base = dict(
        llm_provider="openrouter",
        llm_model="base-model",
        llm_fallback_providers="bedrock",
        openrouter_api_key="or-key",
        bedrock_region="us-east-1",
        bedrock_model="bedrock-model",
    )
    base.update(overrides)
    return Settings(_env_file=None, **base)


class _Response:
    status_code = 200

    def __init__(self) -> None:
        self.payload = None

    def json(self) -> dict:
        return {
            "model": "openrouter/model",
            "choices": [{"message": {"content": json.dumps({"value": 7})}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 3},
        }


class _Client:
    def __init__(self) -> None:
        self.payload = None
        self.headers = None

    def post(self, _url, headers=None, json=None):
        self.headers = headers
        self.payload = json
        return _Response()


def test_openrouter_structured_output_and_payload():
    client = _Client()
    provider = OpenAICompatibleProvider(
        _settings(),
        base_url="https://openrouter.ai/api/v1",
        api_key="or-key",
        name="openrouter",
        client=client,
    )

    result = provider.structured_output(_Out, "prompt", "openrouter/model")

    assert result.data.value == 7
    assert result.model == "openrouter/model"
    assert result.input_tokens == 10
    assert result.output_tokens == 3
    assert client.payload["response_format"]["type"] == "json_schema"
    assert client.headers["Authorization"] == "Bearer or-key"


def test_openrouter_missing_key_raises():
    provider = OpenAICompatibleProvider(
        _settings(openrouter_api_key=""),
        base_url="https://openrouter.ai/api/v1",
        api_key="",
        name="openrouter",
        client=_Client(),
    )
    with pytest.raises(ProviderError):
        provider.structured_output(_Out, "p", "m")


class _BedrockClient:
    def converse(self, **_kwargs):
        return {
            "output": {"message": {"content": [{"toolUse": {"input": {"value": 9}}}]}},
            "usage": {"inputTokens": 4, "outputTokens": 2},
        }


def test_bedrock_structured_output():
    provider = BedrockProvider(_settings(), client=_BedrockClient())
    result = provider.structured_output(_Out, "p", "bedrock-model")
    assert result.data.value == 9
    assert result.input_tokens == 4
    assert result.output_tokens == 2


class _Fail:
    def structured_output(self, schema, prompt, model):
        raise ProviderError("falhou")


class _Ok:
    def __init__(self, value=1) -> None:
        self.value = value
        self.model = None

    def structured_output(self, schema, prompt, model):
        self.model = model
        return ProviderResult(data=schema(value=self.value), model=model)


def test_fallback_to_next_provider():
    ok = _Ok(5)
    repo = LLMRepository(
        _settings(), providers={"openrouter": _Fail(), "bedrock": ok}
    )

    result = repo.structured_output(_Out, "p", stage="analyze")

    assert result.value == 5
    assert [a.success for a in repo.attempts] == [False, True]
    assert repo.attempts[0].provider == "openrouter"
    assert repo.attempts[1].provider == "bedrock"


def test_all_providers_fail():
    repo = LLMRepository(
        _settings(), providers={"openrouter": _Fail(), "bedrock": _Fail()}
    )
    with pytest.raises(LLMUnavailableError):
        repo.structured_output(_Out, "p")


def test_stage_model_override():
    ok = _Ok()
    repo = LLMRepository(
        _settings(llm_model_analyze="stage-model"),
        providers={"openrouter": ok, "bedrock": ok},
    )
    repo.structured_output(_Out, "p", stage="analyze")
    assert ok.model == "stage-model"


def test_unknown_provider_falls_back():
    ok = _Ok(3)
    repo = LLMRepository(
        _settings(llm_provider="missing"), providers={"bedrock": ok}
    )
    result = repo.structured_output(_Out, "p")
    assert result.value == 3
    assert repo.attempts[0].error == "provider desconhecido"


def test_docs_feature_cites_acs():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    content = (root / "docs/features/F-068-llm-providers.md").read_text(encoding="utf-8")
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005", "AC-006", "AC-007"):
        assert ac in content
    readme = (root / "README.md").read_text(encoding="utf-8")
    assert "OpenRouter" in readme
