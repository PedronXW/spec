"""Provas da F-007 — observabilidade OTel → Langfuse."""

import base64
import tomllib
import weakref
from pathlib import Path

import pytest

import app.repositories.external.telemetry as telemetry
from app.config import Settings

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _reset_telemetry_state():
    telemetry._provider_configured = False
    telemetry._provider_attempted = False
    telemetry._fastapi_instrumented = False
    telemetry._sqlalchemy_instrumented = False
    telemetry._httpx_instrumented = False
    telemetry._celery_instrumented = False
    telemetry._langfuse_client = None
    telemetry._langfuse_signature = None
    telemetry._shutdown_done = False
    yield
    telemetry._langfuse_client = None
    telemetry._langfuse_signature = None
    telemetry._shutdown_done = False


def _settings(**overrides) -> Settings:
    base = dict(
        telemetry_enabled=True,
        langfuse_public_key="pk-test",
        langfuse_secret_key="sk-test",
        langfuse_host="http://langfuse:3000",
        otel_service_name="demand-pipeline",
        otel_exporter_otlp_endpoint="http://langfuse:3000/api/public/otel",
        env="dev",
    )
    base.update(overrides)
    return Settings(**base)


def _compose() -> dict:
    import yaml

    return yaml.safe_load((REPO_ROOT / "docker-compose.yaml").read_text())


def _signal_has_receiver(signal, handler) -> bool:
    for _key, receiver in signal.receivers:
        target = receiver() if isinstance(receiver, weakref.ReferenceType) else receiver
        if target is handler:
            return True
    return False


def _otlp_fakes(monkeypatch):
    exported: dict = {}

    class FakeExporter:
        def __init__(self, endpoint, headers):
            exported["endpoint"] = endpoint
            exported["headers"] = headers

    class FakeProvider:
        def __init__(self, resource=None):
            self.resource = resource
            self.processors = []

        def add_span_processor(self, processor):
            self.processors.append(processor)

        def shutdown(self):
            pass

    class FakeResource:
        @staticmethod
        def create(attrs):
            return attrs

    class FakeBatch:
        def __init__(self, exporter):
            self.exporter = exporter

    class FakeTraceModule:
        def __init__(self):
            self.provider = None

        def set_tracer_provider(self, provider):
            self.provider = provider

        def get_tracer_provider(self):
            return self.provider

    fake_trace = FakeTraceModule()
    monkeypatch.setattr(telemetry, "trace", fake_trace)
    monkeypatch.setattr(
        "opentelemetry.exporter.otlp.proto.http.trace_exporter.OTLPSpanExporter",
        FakeExporter,
    )
    monkeypatch.setattr("opentelemetry.sdk.trace.TracerProvider", FakeProvider)
    monkeypatch.setattr("opentelemetry.sdk.trace.export.BatchSpanProcessor", FakeBatch)
    monkeypatch.setattr("opentelemetry.sdk.resources.Resource", FakeResource)
    return exported, fake_trace


def test_ac001_configure_provider_uses_langfuse_and_is_idempotent(monkeypatch):
    captured: dict = {}

    class FakeLangfuse:
        def __init__(self, **kwargs):
            captured.update(kwargs)

    monkeypatch.setattr("langfuse.Langfuse", FakeLangfuse)

    telemetry._configure_provider(_settings())
    assert captured["public_key"] == "pk-test"
    assert captured["secret_key"] == "sk-test"
    assert captured["host"] == "http://langfuse:3000"
    assert captured["should_export_span"](object()) is True
    assert isinstance(telemetry.get_langfuse_client(), FakeLangfuse)

    captured.clear()
    telemetry._configure_provider(_settings())
    assert captured == {}, "provider não deve ser recriado (idempotência)"

    telemetry._provider_configured = False
    configured: list = []
    monkeypatch.setattr(
        "app.config.get_settings", lambda: _settings(telemetry_enabled=True)
    )
    monkeypatch.setattr(telemetry, "_configure_provider", lambda s: configured.append(s))
    monkeypatch.setattr(telemetry, "_instrument_httpx", lambda s: None)
    monkeypatch.setattr(telemetry, "_instrument_sqlalchemy", lambda: None)
    telemetry.setup_telemetry()
    assert configured, "setup_telemetry habilitado deve configurar o provider"


def test_ac002_fallback_otlp_endpoint_and_disabled_is_noop(monkeypatch):
    exported, fake_trace = _otlp_fakes(monkeypatch)
    monkeypatch.setattr("app.config.get_settings", lambda: _settings())
    monkeypatch.setattr("langfuse.Langfuse", lambda **_kwargs: (_ for _ in ()).throw(RuntimeError()))

    telemetry._configure_provider(_settings(langfuse_public_key="", langfuse_secret_key=""))
    assert exported["endpoint"] == "http://langfuse:3000/api/public/otel/v1/traces"
    assert exported["headers"] == {}
    assert fake_trace.provider is not None
    assert len(fake_trace.provider.processors) == 1
    assert fake_trace.provider.processors[0].exporter.__class__.__name__ == "FakeExporter"

    telemetry._provider_configured = False
    telemetry._provider_attempted = False
    telemetry._configure_provider(_settings())
    expected = base64.b64encode(b"pk-test:sk-test").decode()
    assert exported["headers"]["Authorization"] == f"Basic {expected}"

    telemetry._provider_configured = False
    telemetry._provider_attempted = False
    called: list = []
    monkeypatch.setattr(
        "app.config.get_settings", lambda: _settings(telemetry_enabled=False)
    )
    monkeypatch.setattr(telemetry, "_configure_provider", lambda s: called.append("provider"))
    monkeypatch.setattr(telemetry, "_instrument_httpx", lambda s: called.append("httpx"))
    monkeypatch.setattr(telemetry, "_instrument_sqlalchemy", lambda: called.append("sqlalchemy"))
    telemetry.setup_telemetry()
    assert called == [], "TELEMETRY_ENABLED=false deve ser no-op"


@pytest.mark.parametrize(
    ("base", "expected"),
    [
        ("http://lf:3000/api/public/otel", "http://lf:3000/api/public/otel/v1/traces"),
        ("http://lf:3000/api/public/otel/", "http://lf:3000/api/public/otel/v1/traces"),
        ("http://lf:4318/v1/traces", "http://lf:4318/v1/traces"),
    ],
)
def test_otlp_traces_endpoint_normalization(base: str, expected: str):
    assert telemetry._otlp_traces_endpoint(base) == expected


def test_ac003_llm_callbacks_only_when_telemetry_enabled(monkeypatch):
    from app.repositories.external.llm_client import LLMService

    created: list = []

    class FakeHandler:
        def __init__(self, *, public_key=None):
            self.public_key = public_key
            created.append(self)

    monkeypatch.setattr("langfuse.langchain.CallbackHandler", FakeHandler)
    monkeypatch.setattr(
        "app.repositories.external.llm_client.ensure_langfuse_client", lambda _settings: object()
    )

    service = LLMService(_settings())
    callbacks = service._callbacks()
    assert len(callbacks) == 1 and isinstance(callbacks[0], FakeHandler)
    assert callbacks[0].public_key == "pk-test"
    assert service._callbacks() is callbacks, "callback deve ser cacheado"
    assert len(created) == 1

    class FakeRunnable:
        def __init__(self):
            self.config = None

        def invoke(self, prompt, config=None):
            self.config = config
            return "ok"

    runnable = FakeRunnable()
    assert service._invoke(runnable, "prompt") == "ok"
    assert runnable.config and runnable.config["callbacks"]

    sem_chaves = LLMService(_settings(langfuse_public_key="", langfuse_secret_key=""))
    assert sem_chaves._callbacks() == []
    desligada = LLMService(_settings(telemetry_enabled=False))
    assert desligada._callbacks() == []

    class Boom:
        def __init__(self, *, public_key=None):
            raise RuntimeError("sem langfuse")

    monkeypatch.setattr("langfuse.langchain.CallbackHandler", Boom)
    assert LLMService(_settings())._callbacks() == []


def test_ac004_app_and_worker_call_setup(monkeypatch):
    import app.main as main

    calls: list = []
    monkeypatch.setattr(
        main, "setup_telemetry", lambda app=None, **kw: calls.append(("app", app, kw))
    )
    main.create_app()
    assert calls and calls[0][0] == "app" and calls[0][1] is not None

    import app.jobs.celery_app as celery_module

    assert _signal_has_receiver(
        celery_module.worker_process_init, celery_module._init_worker_telemetry
    )
    assert _signal_has_receiver(
        celery_module.worker_process_shutdown, celery_module._shutdown_worker_telemetry
    )
    monkeypatch.setattr(
        celery_module,
        "setup_telemetry",
        lambda app=None, instrument_celery=False: calls.append(("celery", instrument_celery)),
    )
    monkeypatch.setattr(celery_module, "shutdown_telemetry", lambda: calls.append(("shutdown",)))
    celery_module._init_worker_telemetry()
    celery_module._shutdown_worker_telemetry()
    assert ("celery", True) in calls
    assert ("shutdown",) in calls


def test_shutdown_telemetry_flushes_client_or_provider(monkeypatch):
    events: list = []

    class FakeClient:
        def shutdown(self):
            events.append("client")

    class FakeProvider:
        def shutdown(self):
            events.append("provider")

    telemetry._langfuse_client = FakeClient()
    telemetry._provider_configured = True
    monkeypatch.setattr(telemetry.trace, "get_tracer_provider", lambda: FakeProvider())
    telemetry.shutdown_telemetry()
    assert events == ["client"], "com client Langfuse, não faz shutdown duplo do provider"
    assert telemetry._langfuse_client is None
    assert telemetry._provider_configured is True

    events.clear()
    telemetry._langfuse_client = None
    telemetry._shutdown_done = False
    telemetry.shutdown_telemetry()
    assert events == ["provider"], "sem client, encerra o TracerProvider"


def test_instrumenters_are_idempotent(monkeypatch):
    calls: list = []

    class FakeFastAPI:
        @staticmethod
        def instrument_app(app):
            calls.append(("fastapi", app))

    class FakeHttpx:
        @staticmethod
        def instrument(excluded_urls=None):
            calls.append(("httpx", excluded_urls))

    class FakeSQLAlchemy:
        def instrument(self, engine=None):
            calls.append(("sqlalchemy", engine))

    class FakeCelery:
        def instrument(self):
            calls.append(("celery", None))

    monkeypatch.setattr("opentelemetry.instrumentation.fastapi.FastAPIInstrumentor", FakeFastAPI)
    monkeypatch.setattr("opentelemetry.instrumentation.httpx.HTTPXClientInstrumentor", FakeHttpx)
    monkeypatch.setattr(
        "opentelemetry.instrumentation.sqlalchemy.SQLAlchemyInstrumentor", FakeSQLAlchemy
    )
    monkeypatch.setattr("opentelemetry.instrumentation.celery.CeleryInstrumentor", FakeCelery)

    app = object()
    telemetry._instrument_fastapi(app)
    telemetry._instrument_fastapi(app)
    telemetry._instrument_httpx(_settings())
    telemetry._instrument_httpx(_settings())
    telemetry._instrument_sqlalchemy()
    telemetry._instrument_sqlalchemy()
    telemetry._instrument_celery()
    telemetry._instrument_celery()

    assert [call[0] for call in calls] == ["fastapi", "httpx", "sqlalchemy", "celery"]
    assert calls[1][1] == "http://langfuse:3000"


def test_lifespan_shutdown_calls_shutdown_telemetry(monkeypatch):
    from fastapi.testclient import TestClient

    import app.main as main

    called: list = []
    monkeypatch.setattr(main, "shutdown_telemetry", lambda: called.append(True))
    with TestClient(main.create_app()) as client:
        assert client.get("/health").status_code == 200
    assert called, "lifespan deve chamar shutdown_telemetry no shutdown"


def test_ac005_compose_wires_otlp_to_langfuse():
    data = _compose()
    for name in ("backend", "worker"):
        env = data["services"][name]["environment"]
        assert env["OTEL_EXPORTER_OTLP_ENDPOINT"] == "http://langfuse:3000/api/public/otel"
        assert env["LANGFUSE_HOST"] == "http://langfuse:3000"
        assert "LANGFUSE_PUBLIC_KEY" in env
        assert "LANGFUSE_SECRET_KEY" in env
    assert "minio-init" in data["services"]["langfuse"]["depends_on"]
    assert "minio-init" in data["services"]["langfuse-worker"]["depends_on"]
    for name in ("langfuse", "langfuse-worker"):
        depends = data["services"][name]["depends_on"]["minio-init"]
        assert depends["condition"] == "service_completed_successfully"


def test_ac006_minio_init_creates_langfuse_buckets():
    data = _compose()
    service = data["services"]["minio-init"]
    assert service["image"].startswith("amazon/aws-cli")
    entrypoint = str(service["entrypoint"])
    assert "http://minio:9000" in entrypoint
    for bucket in (
        data["services"]["langfuse"]["environment"]["LANGFUSE_S3_EVENT_UPLOAD_BUCKET"],
        data["services"]["langfuse"]["environment"]["LANGFUSE_S3_MEDIA_UPLOAD_BUCKET"],
    ):
        assert f"s3 mb s3://{bucket}" in entrypoint


def test_ac007_env_example_documents_telemetry_and_langfuse_init():
    content = (REPO_ROOT / ".env.example").read_text()
    values = {
        line.split("=", 1)[0]: line.split("=", 1)[1]
        for line in content.splitlines()
        if "=" in line and not line.strip().startswith("#")
    }
    assert values.get("TELEMETRY_ENABLED") == "true"
    assert values.get("LANGFUSE_INIT_ORG_ID")
    assert values.get("LANGFUSE_INIT_PROJECT_ID")
    password = values.get("LANGFUSE_INIT_USER_PASSWORD")
    assert password is not None and len(password) >= 8


def test_ac008_greenlet_dependency_declared():
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text())
    deps = data["project"]["dependencies"]
    assert any(dep.split(">=")[0].strip() == "greenlet" for dep in deps)
