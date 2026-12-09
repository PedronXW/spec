"""Setup de observabilidade OpenTelemetry (best-effort, não falha sem backend)."""

from opentelemetry import trace


def get_tracer(name: str = "demand-pipeline"):
    """Retorna um tracer OTel; no-op se o SDK não estiver configurado."""
    return trace.get_tracer(name)