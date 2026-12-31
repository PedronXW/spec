"""F-053: dono único do client Langfuse entre telemetria e LLM."""

from pathlib import Path

import pytest

import app.repositories.external.telemetry as telemetry
from app.config import Settings
from app.repositories.external.llm_client import LLMService

REPO_ROOT = Path(__file__).resolve().parents[1]


def _settings(**overrides) -> Settings:
    base = dict(
        telemetry_enabled=True,
        langfuse_public_key="pk-settings",
        langfuse_secret_key="sk-settings",
        langfuse_host="http://settings:3000",
        otel_service_name="demand-pipeline",
        otel_exporter_otlp_endpoint="http://settings:3000/api/public/otel",
        env="dev",
    )
    base.update(overrides)
    return Settings(_env_file=None, **base)


@pytest.fixture(autouse=True)
def _reset_state(monkeypatch):
    telemetry._provider_configured = False
    telemetry._provider_attempted = False
    telemetry._langfuse_client = None
    telemetry._langfuse_signature = None
    telemetry._shutdown_done = False
    monkeypatch.setenv("LANGFUSE_MEDIA_UPLOAD_ENABLED", "false")
    yield
    telemetry._provider_configured = False
    telemetry._provider_attempted = False
    telemetry._langfuse_client = None
    telemetry._langfuse_signature = None
    telemetry._shutdown_done = False


def test_ensure_langfuse_client_is_idempotent_and_uses_settings(monkeypatch):
    captured: list[dict] = []

    class FakeLangfuse:
        def __init__(self, **kwargs):
            captured.append(kwargs)

    monkeypatch.setattr("langfuse.Langfuse", FakeLangfuse)

    first = telemetry.ensure_langfuse_client(_settings())
    second = telemetry.ensure_langfuse_client(_settings())

    assert first is second
    assert len(captured) == 1
    assert captured[0]["public_key"] == "pk-settings"
    assert captured[0]["host"] == "http://settings:3000"
    assert captured[0]["environment"] == "dev"
    assert captured[0]["should_export_span"](object()) is True

    assert telemetry.ensure_langfuse_client(
        _settings(langfuse_public_key="pk-other")
    ) is None
    assert len(captured) == 1

    telemetry._provider_configured = False
    telemetry._langfuse_client = None
    telemetry._langfuse_signature = None
    assert telemetry.ensure_langfuse_client(_settings(telemetry_enabled=False)) is None
    assert telemetry.ensure_langfuse_client(
        _settings(langfuse_public_key="", langfuse_secret_key="")
    ) is None
    assert len(captured) == 1


def test_llm_callbacks_initialize_client_before_handler(monkeypatch):
    settings = _settings()
    events: list[str] = []
    sentinel = object()

    def fake_ensure(received: Settings):
        events.append("ensure")
        return sentinel

    class FakeHandler:
        def __init__(self, *, public_key=None):
            events.append("handler")
            self.public_key = public_key

    monkeypatch.setattr(
        "app.repositories.external.llm_client.ensure_langfuse_client", fake_ensure
    )
    monkeypatch.setattr("langfuse.langchain.CallbackHandler", FakeHandler)

    callbacks = LLMService(settings)._callbacks()

    assert events == ["ensure", "handler"]
    assert len(callbacks) == 1
    assert callbacks[0].public_key == "pk-settings"

    events.clear()

    def ensure_none(received: Settings):
        events.append("ensure")
        return None

    monkeypatch.setattr(
        "app.repositories.external.llm_client.ensure_langfuse_client", ensure_none
    )
    assert LLMService(settings)._callbacks() == []
    assert events == ["ensure"], "deve tentar o client novamente antes de desistir"


def test_callback_before_setup_does_not_create_env_client(monkeypatch):
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-env")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-env")
    monkeypatch.setenv("LANGFUSE_HOST", "http://env-wrong:3000")
    captured: dict = {}
    created: list = []

    class FakeLangfuse:
        def __init__(self, **kwargs):
            captured.update(kwargs)
            created.append(self)

    class FakeHandler:
        def __init__(self, *, public_key=None):
            self.public_key = public_key

    monkeypatch.setattr("langfuse.Langfuse", FakeLangfuse)
    monkeypatch.setattr("langfuse.langchain.CallbackHandler", FakeHandler)
    settings = _settings()

    callbacks = LLMService(settings)._callbacks()

    assert callbacks, "callback deve ser criado com o client da telemetria"
    assert callbacks[0].public_key == "pk-settings"
    assert captured["public_key"] == "pk-settings"
    assert captured["host"] == "http://settings:3000"
    assert captured["environment"] == "dev"
    assert captured["should_export_span"](object()) is True
    assert len(created) == 1


def test_shutdown_telemetry_single_owner_and_reset(monkeypatch):
    events: list = []

    class FakeClient:
        def shutdown(self):
            events.append("client")

    class FakeProvider:
        def shutdown(self):
            events.append("provider")

    telemetry._provider_configured = True
    telemetry._langfuse_client = FakeClient()
    monkeypatch.setattr(telemetry.trace, "get_tracer_provider", lambda: FakeProvider())

    telemetry.shutdown_telemetry()
    telemetry.shutdown_telemetry()

    assert events == ["client"]
    assert telemetry._langfuse_client is None
    assert telemetry._provider_configured is True


def test_ensure_langfuse_client_retries_after_sdk_failure(monkeypatch):
    attempts: list[dict] = []
    state = {"fail": True}

    def factory(**kwargs):
        attempts.append(kwargs)
        if state["fail"]:
            raise RuntimeError("falha transitória")
        return object()

    monkeypatch.setattr("langfuse.Langfuse", factory)
    telemetry._provider_configured = True

    assert telemetry.ensure_langfuse_client(_settings()) is None
    state["fail"] = False

    assert telemetry.ensure_langfuse_client(_settings()) is not None
    assert len(attempts) == 2


def test_shutdown_telemetry_clears_client_when_shutdown_raises():
    class FakeClient:
        def shutdown(self):
            raise RuntimeError("falha")

    telemetry._provider_configured = True
    telemetry._langfuse_client = FakeClient()

    telemetry.shutdown_telemetry()
    telemetry.shutdown_telemetry()

    assert telemetry._langfuse_client is None
    assert telemetry._shutdown_done is True


def test_docs_feature_cites_acs():
    content = (
        REPO_ROOT / "docs/features/F-053-llm-observability-single-owner.md"
    ).read_text()
    for ac in ("AC-001", "AC-002", "AC-003", "AC-004", "AC-005"):
        assert ac in content
