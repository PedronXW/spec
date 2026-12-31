"""Service de observabilidade (spans/tracing)."""

from app.integrations.telemetry import get_tracer

__all__ = ["get_tracer"]
