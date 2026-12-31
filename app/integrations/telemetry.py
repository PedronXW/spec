"""Setup de observabilidade OpenTelemetry + Langfuse (best-effort)."""

import base64
import logging
import re
from typing import TYPE_CHECKING, Any

from opentelemetry import trace

if TYPE_CHECKING:
    from fastapi import FastAPI

    from app.config.settings import Settings

logger = logging.getLogger(__name__)

_provider_configured = False
_provider_attempted = False
_fastapi_instrumented = False
_sqlalchemy_instrumented = False
_httpx_instrumented = False
_celery_instrumented = False
_langfuse_client: Any = None
_langfuse_signature: tuple[str, str, str, str] | None = None
_shutdown_done = False


def _langfuse_signature_of(settings: "Settings") -> tuple[str, str, str, str]:
    """Chave estável da configuração usada pelo client (sem expor em logs)."""
    return (
        settings.langfuse_public_key,
        settings.langfuse_secret_key,
        settings.langfuse_host,
        settings.env,
    )


def get_tracer(name: str = "demand-pipeline"):
    """Retorna um tracer OTel; no-op se o SDK não estiver configurado."""
    return trace.get_tracer(name)


def _otlp_traces_endpoint(base_url: str) -> str:
    """Normaliza o endpoint OTLP HTTP para a rota de traces (/v1/traces)."""
    endpoint = base_url.rstrip("/")
    if endpoint.endswith("/v1/traces"):
        return endpoint
    return f"{endpoint}/v1/traces"


def _create_langfuse_client(settings: "Settings") -> Any | None:
    """Cria o client Langfuse a partir de Settings, mantendo a instância única."""
    global _langfuse_client, _langfuse_signature

    if _langfuse_client is not None:
        return _langfuse_client

    try:
        from langfuse import Langfuse

        _langfuse_client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
            environment=settings.env,
            should_export_span=lambda _span: True,
        )
        _langfuse_signature = _langfuse_signature_of(settings)
        return _langfuse_client
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "Langfuse indisponível (%s); usando exporter OTLP genérico",
            type(exc).__name__,
        )
        return None


def _configure_provider(settings: "Settings") -> None:
    """Configura o TracerProvider global exportando para o Langfuse.

    Se as chaves do Langfuse estiverem presentes, usa o SDK oficial (que cria o
    TracerProvider global e envia todos os spans para o Langfuse). Caso contrário,
    cai para um exporter OTLP HTTP genérico apontado para OTEL_EXPORTER_OTLP_ENDPOINT.
    """
    global _provider_configured, _provider_attempted

    if _provider_configured or _provider_attempted:
        return
    _provider_attempted = True

    if settings.langfuse_public_key and settings.langfuse_secret_key:
        if _create_langfuse_client(settings) is not None:
            _provider_configured = True
            return

    try:
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        headers: dict[str, str] = {}
        if settings.langfuse_public_key and settings.langfuse_secret_key:
            credentials = f"{settings.langfuse_public_key}:{settings.langfuse_secret_key}"
            encoded = base64.b64encode(credentials.encode()).decode()
            headers["Authorization"] = f"Basic {encoded}"

        exporter = OTLPSpanExporter(
            endpoint=_otlp_traces_endpoint(settings.otel_exporter_otlp_endpoint),
            headers=headers,
        )
        provider = TracerProvider(
            resource=Resource.create({"service.name": settings.otel_service_name})
        )
        provider.add_span_processor(BatchSpanProcessor(exporter))
        trace.set_tracer_provider(provider)
        _provider_configured = True
    except Exception as exc:  # noqa: BLE001
        logger.warning("Não foi possível configurar o exporter OTLP (%s)", type(exc).__name__)


def _instrument_fastapi(app: "FastAPI") -> None:
    global _fastapi_instrumented

    if _fastapi_instrumented:
        return
    try:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app)
        _fastapi_instrumented = True
    except Exception:  # noqa: BLE001
        logger.warning("Falha ao instrumentar FastAPI", exc_info=True)


def _instrument_sqlalchemy() -> None:
    global _sqlalchemy_instrumented

    if _sqlalchemy_instrumented:
        return
    try:
        from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor

        from app.db.session import engine

        SQLAlchemyInstrumentor().instrument(engine=engine)
        _sqlalchemy_instrumented = True
    except Exception:  # noqa: BLE001
        logger.warning("Falha ao instrumentar SQLAlchemy", exc_info=True)


def _instrument_httpx(settings: "Settings") -> None:
    global _httpx_instrumented

    if _httpx_instrumented:
        return
    try:
        from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

        excluded = re.escape(settings.langfuse_host) if settings.langfuse_host else None
        HTTPXClientInstrumentor().instrument(excluded_urls=excluded)
        _httpx_instrumented = True
    except Exception:  # noqa: BLE001
        logger.warning("Falha ao instrumentar HTTPX", exc_info=True)


def _instrument_celery() -> None:
    global _celery_instrumented

    if _celery_instrumented:
        return
    try:
        from opentelemetry.instrumentation.celery import CeleryInstrumentor

        CeleryInstrumentor().instrument()
        _celery_instrumented = True
    except Exception:  # noqa: BLE001
        logger.warning("Falha ao instrumentar Celery", exc_info=True)


def setup_telemetry(app: "FastAPI | None" = None, *, instrument_celery: bool = False) -> None:
    """Inicializa tracing OTel (best-effort) e instrumenta as camadas do app.

    Idempotente: pode ser chamado pelo backend (com `app`) e pelo worker (com
    `instrument_celery=True`) sem duplicar providers/instrumentações.
    """
    from app.config.settings import get_settings

    settings = get_settings()
    if not settings.telemetry_enabled:
        return

    _configure_provider(settings)
    _instrument_httpx(settings)
    _instrument_sqlalchemy()
    if app is not None:
        _instrument_fastapi(app)
    if instrument_celery:
        _instrument_celery()


def ensure_langfuse_client(settings: "Settings") -> Any | None:
    """Garante o client Langfuse único a partir de Settings.

    Retorna ``None`` quando a telemetria está desligada, quando faltam chaves,
    quando o SDK não pôde ser inicializado ou quando o client existente foi
    criado com outra configuração. Chamadas repetidas são idempotentes.
    """
    global _provider_configured

    if not settings.telemetry_enabled or _shutdown_done:
        return None
    if not (settings.langfuse_public_key and settings.langfuse_secret_key):
        return None
    if _langfuse_client is not None:
        current = _langfuse_signature_of(settings)
        if _langfuse_signature is not None and _langfuse_signature != current:
            logger.warning(
                "Langfuse já inicializado com outra configuração; mantendo o client existente"
            )
            return None
        return _langfuse_client
    client = _create_langfuse_client(settings)
    if client is not None:
        _provider_configured = True
        return client
    if not _provider_configured and not _provider_attempted:
        _configure_provider(settings)
    return _langfuse_client


def get_langfuse_client() -> Any:
    """Retorna o client Langfuse configurado (ou None se tracing não estiver ativo)."""
    return _langfuse_client


def shutdown_telemetry() -> None:
    """Faz flush/desligamento best-effort (FastAPI lifespan e worker Celery).

    O TracerProvider global é one-shot no processo: após o shutdown não tentamos
    reconfigurá-lo (`_provider_configured` permanece True).
    """
    global _langfuse_client, _langfuse_signature, _shutdown_done

    if _shutdown_done:
        return

    used_langfuse = _langfuse_client is not None
    if used_langfuse:
        try:
            _langfuse_client.shutdown()
        except Exception:  # noqa: BLE001
            logger.warning("Falha ao finalizar client Langfuse", exc_info=True)
        _langfuse_client = None
        _langfuse_signature = None

    if not used_langfuse:
        provider = trace.get_tracer_provider()
        shutdown = getattr(provider, "shutdown", None)
        if callable(shutdown):
            try:
                shutdown()
            except Exception:  # noqa: BLE001
                logger.warning("Falha ao finalizar TracerProvider", exc_info=True)
    _shutdown_done = True

