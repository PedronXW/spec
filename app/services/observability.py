"""Service de observabilidade (spans/tracing)."""

from app.repositories.external.telemetry import get_tracer

__all__ = ["get_tracer"]
