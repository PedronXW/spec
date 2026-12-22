"""Serviços de verificação (Postgres/pgvector, Redis) e build/smoke do alvo."""

from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import Any

import yaml


class ServiceStack:
    """Sobe Postgres/pgvector e Redis numa rede isolada para o verify."""

    def __init__(
        self,
        client: Any,
        *,
        pg_image: str = "pgvector/pgvector:pg16",
        redis_image: str = "redis:7-alpine",
        user: str = "rag",
        password: str = "rag",
        db: str = "rag",
    ) -> None:
        self._client = client
        self._pg_image = pg_image
        self._redis_image = redis_image
        self._user = user
        self._password = password
        self._db = db
        self.network_name = ""
        self.env: dict[str, str] = {}
        self._network = None
        self._containers: list[Any] = []

    def _wait(self, container: Any, command: list[str], attempts: int = 30) -> bool:
        for _ in range(attempts):
            try:
                code, _ = container.exec_run(command)
                if code == 0:
                    return True
            except Exception:  # noqa: BLE001
                pass
            time.sleep(1)
        return False

    def start(self) -> ServiceStack:
        suffix = uuid.uuid4().hex[:8]
        self._network = self._client.networks.create(f"dp-svc-{suffix}", driver="bridge")
        self.network_name = self._network.name
        pg_name = f"dp-pg-{suffix}"
        redis_name = f"dp-redis-{suffix}"
        pg = self._client.containers.run(
            self._pg_image,
            name=pg_name,
            network=self.network_name,
            environment={
                "POSTGRES_USER": self._user,
                "POSTGRES_PASSWORD": self._password,
                "POSTGRES_DB": self._db,
            },
            detach=True,
            remove=False,
        )
        redis = self._client.containers.run(
            self._redis_image,
            name=redis_name,
            network=self.network_name,
            detach=True,
            remove=False,
        )
        self._containers = [pg, redis]
        if not self._wait(pg, ["pg_isready", "-U", self._user, "-d", self._db]):
            raise RuntimeError("postgres não ficou pronto")
        if not self._wait(redis, ["redis-cli", "ping"]):
            raise RuntimeError("redis não ficou pronto")
        self.env = {
            "DATABASE_URL": (
                f"postgresql://{self._user}:{self._password}@{pg_name}:5432/{self._db}"
            ),
            "REDIS_URL": f"redis://{redis_name}:6379/0",
        }
        return self

    def stop(self) -> None:
        for container in self._containers:
            try:
                container.remove(force=True)
            except Exception:  # noqa: BLE001
                pass
        if self._network is not None:
            try:
                self._network.remove()
            except Exception:  # noqa: BLE001
                pass


def validate_compose(workdir: str) -> tuple[bool, str]:
    for name in ("docker-compose.yaml", "docker-compose.yml"):
        path = Path(workdir) / name
        if path.is_file():
            try:
                data = yaml.safe_load(path.read_text())
            except Exception as exc:  # noqa: BLE001
                return False, f"{name}: YAML inválido: {exc}"
            if not isinstance(data, dict) or not isinstance(data.get("services"), dict):
                return False, f"{name}: sem 'services'"
    return True, ""


def build_target_image(client: Any, workdir: str, tag: str) -> tuple[str | None, str]:
    if not (Path(workdir) / "Dockerfile").is_file():
        return None, ""
    try:
        client.images.build(path=str(workdir), tag=tag, rm=True)
    except Exception as exc:  # noqa: BLE001
        return None, f"build falhou: {type(exc).__name__}: {exc}"[:500]
    return tag, ""


def smoke_target(
    client: Any,
    image: str,
    network: str,
    environment: dict[str, str],
    port: int = 8000,
) -> tuple[bool, str]:
    suffix = uuid.uuid4().hex[:8]
    app_name = f"dp-app-{suffix}"
    app = None
    try:
        app = client.containers.run(
            image,
            name=app_name,
            network=network,
            environment=environment,
            extra_hosts={"host.docker.internal": "host-gateway"},
            detach=True,
            remove=False,
        )
        script = (
            "import sys, time, urllib.request\n"
            "for _ in range(30):\n"
            "    try:\n"
            f"        urllib.request.urlopen('http://{app_name}:{port}/health', timeout=2)\n"
            f"        urllib.request.urlopen('http://{app_name}:{port}/health/ready', timeout=2)\n"
            "        sys.exit(0)\n"
            "    except Exception:\n"
            "        time.sleep(2)\n"
            "sys.exit(1)\n"
        )
        try:
            client.containers.run(
                "python:3.12-slim",
                ["python", "-c", script],
                network=network,
                remove=True,
                detach=False,
            )
        except Exception as exc:  # noqa: BLE001
            return False, f"smoke falhou: {type(exc).__name__}: {exc}"[:500]
        return True, ""
    finally:
        if app is not None:
            try:
                app.remove(force=True)
            except Exception:  # noqa: BLE001
                pass
