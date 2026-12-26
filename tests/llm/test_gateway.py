"""F-023: model gateway multi-provider."""

import pytest
from pydantic import BaseModel, ValidationError

from app.config.settings import Settings
from app.llm.gateway import (
    GatewayError,
    ModelGateway,
    ProviderError,
)


class Echo(BaseModel):
    text: str


class FakeProvider:
    def __init__(self, name: str, fail: bool = False, payload=None):
        self.name = name
        self.fail = fail
        self.payload = payload or {"text": f"ok-{name}"}
        self.calls = []

    def structured_output(self, schema, prompt, model):
        self.calls.append(model)
        if self.fail:
            raise ProviderError(f"{self.name} indisponível")
        return schema.model_validate(self.payload), {
            "model": model,
            "input_tokens": 11,
            "output_tokens": 7,
        }


def _settings(**overrides) -> Settings:
    values = {
        "llm_provider": "fake1",
        "llm_model": "base-model",
        "jwt_secret": "x" * 40,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def test_provider_selection_and_stage_model():
    fake = FakeProvider("fake1")
    gateway = ModelGateway(
        _settings(llm_model_analyze="strong-model"), providers={"fake1": fake}
    )

    result = gateway.structured_output(Echo, "prompt", stage="analyze")

    assert result.data.text == "ok-fake1"
    assert result.provider == "fake1"
    assert result.model == "strong-model"
    assert fake.calls == ["strong-model"]


def test_fallback():
    bad = FakeProvider("fake1", fail=True)
    good = FakeProvider("fake2")
    gateway = ModelGateway(
        _settings(llm_fallback_providers="fake2"),
        providers={"fake1": bad, "fake2": good},
    )

    result = gateway.structured_output(Echo, "prompt")

    assert result.provider == "fake2"
    assert result.data.text == "ok-fake2"
    assert [attempt.success for attempt in result.usage] == [False, True]
    assert result.usage[0].provider == "fake1"
    assert result.usage[1].provider == "fake2"


def test_usage():
    gateway = ModelGateway(
        _settings(), providers={"fake1": FakeProvider("fake1")}
    )

    result = gateway.structured_output(Echo, "prompt", stage="review")

    call = result.usage[-1]
    assert call.stage == "review"
    assert call.provider == "fake1"
    assert call.model == "base-model"
    assert call.input_tokens == 11
    assert call.output_tokens == 7
    assert call.latency_ms >= 0
    assert call.success is True


def test_errors():
    gateway = ModelGateway(_settings(llm_provider="missing"), providers={})
    with pytest.raises(GatewayError):
        gateway.structured_output(Echo, "prompt")

    invalid = FakeProvider("bad-json", payload={"wrong": 1})
    gateway = ModelGateway(_settings(), providers={"fake1": invalid})
    with pytest.raises(GatewayError):
        gateway.structured_output(Echo, "prompt")

    with pytest.raises(ValidationError):
        Echo.model_validate({"wrong": 1})


def test_all_providers_fail():
    gateway = ModelGateway(
        _settings(llm_fallback_providers="fake2"),
        providers={
            "fake1": FakeProvider("fake1", fail=True),
            "fake2": FakeProvider("fake2", fail=True),
        },
    )
    with pytest.raises(GatewayError):
        gateway.structured_output(Echo, "prompt")
