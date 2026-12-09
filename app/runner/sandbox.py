"""Sandbox de execução — interface + provider local (temp dir)."""

from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


class SandboxProvider(ABC):
    """Interface de sandbox: prepara um workdir, aplica mudanças, limpa."""

    @abstractmethod
    @contextmanager
    def prepare(self) -> Iterator[str]:
        """Retorna um workdir isolado para a execução."""

    @abstractmethod
    def apply(self, files: list[dict]) -> None:
        """Aplica mudanças (arquivos) dentro do workdir atual."""


class LocalSandboxProvider(SandboxProvider):
    """Provider local: executa em um TemporaryDirectory (sem Docker)."""

    def __init__(self) -> None:
        self._workdir: str | None = None

    @contextmanager
    def prepare(self) -> Iterator[str]:
        with TemporaryDirectory(prefix="dp-sandbox-") as tmp:
            self._workdir = tmp
            yield tmp
            self._workdir = None

    def apply(self, files: list[dict]) -> None:
        if self._workdir is None:
            raise RuntimeError("sandbox não preparado; use prepare() antes de apply()")
        root = Path(self._workdir).resolve()
        for change in files:
            raw_path = change["path"]
            candidate = Path(raw_path)
            if candidate.is_absolute():
                raise ValueError(f"caminho absoluto não permitido no sandbox: {raw_path}")
            target = (root / raw_path).resolve()
            if not target.is_relative_to(root):
                raise ValueError(f"caminho fora do sandbox: {raw_path}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(change["content"], encoding="utf-8")