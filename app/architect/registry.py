"""Registro de ferramentas do Arquiteto."""

import re

from app.contracts import ToolManifest

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


class ToolRegistryError(Exception):
    pass


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolManifest] = {}

    def register(self, manifest: ToolManifest) -> ToolManifest:
        if not SEMVER.match(manifest.version):
            raise ToolRegistryError(f"versão inválida: {manifest.version}")
        if manifest.name in self._tools:
            raise ToolRegistryError(f"ferramenta duplicada: {manifest.name}")
        self._tools[manifest.name] = manifest
        return manifest

    def get(self, name: str) -> ToolManifest | None:
        return self._tools.get(name)

    def list(self) -> list[ToolManifest]:
        return list(self._tools.values())
