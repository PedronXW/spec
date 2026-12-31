"""Sandbox de execução — providers local (temp dir) e Docker isolado."""

import os
import shlex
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
        root = os.environ.get("SANDBOX_WORKDIR_ROOT") or None
        with TemporaryDirectory(prefix="dp-sandbox-", dir=root) as tmp:
            self._workdir = tmp
            try:
                yield tmp
            finally:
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


def _pytest_command(paths: list[str], coverage: bool = False) -> str:
    """Comando shell executado no container: instala pytest/alvo e roda pytest."""
    safe: list[str] = []
    for path in paths:
        if path.startswith("-") or Path(path).is_absolute():
            raise ValueError(f"caminho de teste inválido: {path}")
        safe.append(path if path.startswith("./") else f"./{path}")
    quoted = " ".join(shlex.quote(path) for path in safe)
    suffix = f" {quoted}" if quoted else ""
    cov = " --cov=app --cov-report=json:cov.json" if coverage else ""
    packages = "pytest pytest-cov" if coverage else "pytest"
    return (
        "set -e; "
        f"python -m pip install --quiet --disable-pip-version-check {packages}; "
        "if [ -f pyproject.toml ] || [ -f setup.py ]; then "
        "python -m pip install --quiet --disable-pip-version-check .; "
        "fi; "
        f"python -m pytest -q -p no:cacheprovider{cov}{suffix}"
    )


class DockerSandboxProvider(LocalSandboxProvider):
    """Executa pytest num container isolado com o workdir montado em /work."""

    def __init__(
        self,
        client=None,
        image: str = "python:3.12-slim",
        timeout: int = 300,
        volumes_from: str = "",
    ) -> None:
        super().__init__()
        self._client = client
        self._image = image
        self._timeout = timeout
        self._volumes_from = volumes_from

    def _docker(self):
        if self._client is not None:
            return self._client
        import docker

        return docker.from_env()

    def run_pytest(
        self,
        paths: list[str],
        workdir: str | None = None,
        network: str | None = None,
        environment: dict[str, str] | None = None,
        extra_hosts: dict[str, str] | None = None,
        coverage: bool = False,
    ) -> tuple[bool, str]:
        root = workdir or self._workdir
        if root is None:
            raise RuntimeError("sandbox não preparado; use prepare() antes de run_pytest()")

        container = None
        base_env = {
            "PIP_DISABLE_PIP_VERSION_CHECK": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        if environment:
            base_env.update(environment)
        kwargs = {
            "working_dir": root if self._volumes_from else "/work",
            "network_mode": "bridge",
            "detach": True,
            "remove": False,
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges"],
            "pids_limit": 256,
            "mem_limit": "2g",
            "stdout": True,
            "stderr": True,
            "environment": base_env,
        }
        if network:
            kwargs["network"] = network
            kwargs.pop("network_mode", None)
        if extra_hosts:
            kwargs["extra_hosts"] = extra_hosts
        if self._volumes_from:
            kwargs["volumes_from"] = [self._volumes_from]
        else:
            kwargs["volumes"] = {root: {"bind": "/work", "mode": "rw"}}
        try:
            container = self._docker().containers.run(
                self._image,
                ["sh", "-c", _pytest_command(paths, coverage)],
                **kwargs,
            )
            result = container.wait(timeout=self._timeout)
            status = int(result.get("StatusCode", 1))
            logs = container.logs(stdout=True, stderr=True, tail=2000)
        except Exception as exc:  # noqa: BLE001
            if type(exc).__name__ in {"ReadTimeout", "Timeout", "TimeoutError"}:
                return False, "timeout ao executar pytest no container"
            raise
        finally:
            if container is not None:
                try:
                    container.remove(force=True)
                except Exception:  # noqa: BLE001 — já removido
                    pass

        output = logs.decode("utf-8", "replace") if isinstance(logs, bytes) else str(logs)
        return status == 0, output[-800:]

