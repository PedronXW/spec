"""AC-003: override de sandbox, defaults e documentação."""

from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load(name: str) -> dict:
    return yaml.safe_load((REPO_ROOT / name).read_text())


def test_main_compose_does_not_expose_docker_socket():
    main = _load("docker-compose.yaml")
    worker = main["services"]["worker"]
    volumes = worker.get("volumes", []) or []

    assert not any("/var/run/docker.sock" in str(v) for v in volumes)
    assert "SANDBOX_PROVIDER" in worker["environment"]
    assert "SANDBOX_TIMEOUT" in worker["environment"]


def test_override_mounts_socket_and_enables_docker():
    override = _load("docker-compose.sandbox.yaml")
    worker = override["services"]["worker"]
    volumes = [str(v) for v in worker.get("volumes", [])]
    env = worker["environment"]

    assert any("/var/run/docker.sock" in v for v in volumes)
    assert any("/sandbox" in v for v in volumes)
    assert env["SANDBOX_PROVIDER"] == "docker"
    assert "SANDBOX_IMAGE" in env
    assert "SANDBOX_TIMEOUT" in env
    assert env["SANDBOX_FALLBACK_LOCAL"] == "false"
    assert env["SANDBOX_WORKDIR_ROOT"] == "/sandbox"
    assert env["SANDBOX_VOLUMES_FROM"] == "demand-pipeline-worker"
    assert "sandbox" in (override.get("volumes") or {})


def test_docs_describe_local_and_docker_modes():
    text = (REPO_ROOT / "docs/features/F-009-sandbox-execucao-alvo.md").read_text()

    assert "local" in text
    assert "docker" in text
    assert "docker-compose.sandbox.yaml" in text
