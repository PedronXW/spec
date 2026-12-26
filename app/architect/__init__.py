"""Arquiteto: registry, ferramentas e assist."""

from app.architect.assist import AssistError, AssistResult, assist, suggest_tools
from app.architect.factory import FactoryError, build_manifest
from app.architect.registry import ToolRegistry, ToolRegistryError

__all__ = [
    "AssistError",
    "AssistResult",
    "FactoryError",
    "ToolRegistry",
    "ToolRegistryError",
    "assist",
    "build_manifest",
    "suggest_tools",
]
