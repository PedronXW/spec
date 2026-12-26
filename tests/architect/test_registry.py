"""F-037: tool registry."""

import pytest

from app.architect.registry import ToolRegistry, ToolRegistryError
from app.contracts import ToolManifest


def _manifest(name="docs", version="1.0.0") -> ToolManifest:
    return ToolManifest(name=name, version=version, entrypoint="run")


def test_register_list_get():
    registry = ToolRegistry()
    manifest = _manifest()
    registry.register(manifest)
    assert registry.get("docs") == manifest
    assert registry.list() == [manifest]


def test_duplicate():
    registry = ToolRegistry()
    registry.register(_manifest())
    with pytest.raises(ToolRegistryError):
        registry.register(_manifest())


def test_invalid_version():
    registry = ToolRegistry()
    with pytest.raises(ToolRegistryError):
        registry.register(_manifest(version="1.0"))
