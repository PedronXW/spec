"""Testes de estrutura do docker-compose full stack (F-001).

Validam o compose sem exigir Docker: parseiam o YAML e verificam serviços,
portas, healthchecks, ordem de dependência, wiring de env, ausência de
segredo hardcoded e documentação. Um teste por AC (prova mecânica via pytest).
"""

from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
COMPOSE = REPO_ROOT / "docker-compose.yaml"

EXPECTED_SERVICES = {
    "postgres",
    "redis",
    "langfuse",
    "langfuse-worker",
    "clickhouse",
    "minio",
    "backend",
    "worker",
    "frontend",
}

EXPECTED_PORTS = {
    "postgres": ("5433", "5432"),
    "redis": ("6379", "6379"),
    "langfuse": ("3000", "3000"),
    "backend": ("8000", "8000"),
    "frontend": ("3001", "3000"),
}

SECRET_KEYWORDS = ("password", "secret", "token", "apikey", "api_key", "api-key", "senha")


def _has_credential_key(line: str) -> bool:
    """True se a linha define uma variável cujo nome carrega credencial."""
    stripped = line.strip().lstrip("-").strip()
    if ":" not in stripped:
        return False
    key = stripped.partition(":")[0].strip().lower()
    return any(kw in key for kw in SECRET_KEYWORDS)


def load_compose() -> dict:
    assert COMPOSE.exists(), f"docker-compose.yaml não existe em {COMPOSE}"
    with COMPOSE.open() as fh:
        data = yaml.safe_load(fh)
    assert isinstance(data, dict) and "services" in data, "compose sem chave 'services'"
    return data


def service(data: dict, name: str) -> dict:
    services = data["services"]
    assert name in services, f"serviço '{name}' ausente no compose"
    return services[name]


def parse_ports(svc: dict) -> dict[str, str]:
    """Extrai mapeamentos 'host:container' de um serviço (formas string ou dict)."""
    result: dict[str, str] = {}
    for item in svc.get("ports", []):
        if isinstance(item, str):
            host, _, container = item.partition(":")
            result[container.split("/")[0]] = host
        elif isinstance(item, dict):
            result[str(item["target"])] = str(item["published"])
    return result


def resolve_env(value: str) -> str:
    """Resolve `${VAR:-default}` para o valor efetivo (default aplicado sem .env)."""
    if value.startswith("${") and ":-" in value:
        return value.split(":-", 1)[1].rstrip("}")
    return value


@pytest.fixture(scope="module")
def compose() -> dict:
    return load_compose()


def test_ac001_servicos_completos_e_sem_ollama(compose: dict) -> None:
    present = set(compose["services"])
    assert EXPECTED_SERVICES <= present, f"faltam serviços: {EXPECTED_SERVICES - present}"
    assert "ollama" not in present, "ollama não deve ficar no compose (serviço externo)"


def test_ac002_mapeamento_de_portas(compose: dict) -> None:
    for name, (host, container) in EXPECTED_PORTS.items():
        ports = parse_ports(service(compose, name))
        assert ports.get(container) == host, f"{name}: esperado {host}:{container}, achado {ports}"


def test_ac003_imagens_backend_worker_frontend(compose: dict) -> None:
    backend = service(compose, "backend")
    worker = service(compose, "worker")
    assert backend.get("build") is not None, "backend precisa de build (Dockerfile raiz)"
    assert worker.get("build") is None, "worker não deve buildar imagem própria (usa a do backend)"
    assert worker.get("image") == backend.get("image"), "backend e worker devem usar a mesma imagem"
    frontend = service(compose, "frontend")
    frontend_build = frontend.get("build")
    assert frontend_build is not None, "frontend precisa de build"
    assert "frontend" in str(frontend_build.get("context", frontend_build))


def test_ac004_depends_on_e_healthchecks(compose: dict) -> None:
    deps = {
        "backend": {"postgres", "redis"},
        "worker": {"postgres", "redis"},
        "langfuse": {"postgres", "redis", "clickhouse", "minio"},
        "langfuse-worker": {"postgres", "redis", "clickhouse", "minio"},
        "frontend": {"backend"},
    }
    for name, required in deps.items():
        svc = service(compose, name)
        depends = svc.get("depends_on") or {}
        assert required <= set(depends), f"{name}: depends_on deve cobrir {required}, tem {set(depends)}"
        conditions = {k: v.get("condition") if isinstance(v, dict) else None for k, v in depends.items()}
        for dep, cond in conditions.items():
            assert cond in ("service_healthy", "service_started", "service_completed_successfully"), f"{name}->{dep}: condição inválida {cond}"
        assert "healthcheck" in svc, f"{name}: falta healthcheck"
    for infra in ("postgres", "redis", "clickhouse", "minio", "langfuse"):
        assert "healthcheck" in service(compose, infra), f"{infra}: falta healthcheck"


def test_ac005_sem_credential_hardcoded(compose: dict) -> None:
    raw = COMPOSE.read_text()
    for line in raw.splitlines():
        if _has_credential_key(line):
            assert "${" in line, f"credencial hardcoded na linha: {line}"
    for line in raw.splitlines():
        if "://" in line and ":@" in line:
            assert "${" in line, f"credencial em URL hardcoded na linha: {line}"
    assert "gho_" not in raw, "token GitHub real não pode estar no compose"


def test_ac006_env_example_documenta_variaveis() -> None:
    env_example = REPO_ROOT / ".env.example"
    assert env_example.exists(), ".env.example ausente na raiz"
    content = env_example.read_text()
    for var in (
        "DATABASE_URL",
        "REDIS_URL",
        "LLM_BASE_URL",
        "LLM_MODEL",
        "LANGFUSE_HOST",
        "GITHUB_TOKEN",
        "GITHUB_PROVIDER",
        "JWT_SECRET",
        "NEXTAUTH_URL",
        "NEXTAUTH_SECRET",
    ):
        assert var in content, f".env.example deve documentar {var}"


def test_ac007_compose_parsiavel_e_validavel() -> None:
    data = load_compose()
    for name in EXPECTED_SERVICES:
        assert isinstance(service(data, name), dict)


def test_ac008_wiring_de_env(compose: dict) -> None:
    for name in ("backend", "worker"):
        env = service(compose, name).get("environment", {})
        assert env.get("DATABASE_URL", "").startswith("postgresql://") and "@postgres:" in env["DATABASE_URL"]
        assert "redis" in env.get("REDIS_URL", "")
        assert "redis" in env.get("CELERY_BROKER_URL", "")
        assert "redis" in env.get("CELERY_RESULT_BACKEND", "")
        assert "langfuse" in env.get("OTEL_EXPORTER_OTLP_ENDPOINT", "")
        assert "langfuse" in env.get("LANGFUSE_HOST", "")
        assert "host.docker.internal" in resolve_env(env.get("LLM_BASE_URL", ""))

    frontend_env = service(compose, "frontend").get("environment", {})
    assert resolve_env(frontend_env.get("NEXT_PUBLIC_API_URL", "")).startswith(
        "http://localhost:8000"
    )
    assert resolve_env(frontend_env.get("NEXTAUTH_URL", "")).startswith("http://localhost:3001")


def test_ac009_documentacao_compose() -> None:
    docs = REPO_ROOT / "docs" / "features" / "F-001-compose-full-stack.md"
    assert docs.exists(), "docs/features/F-001-compose-full-stack.md ausente"
    content = docs.read_text()
    assert "docker compose up" in content, "docs devem citar o comando de subida"
    assert "3001" in content and "8000" in content, "docs devem citar endpoints"
    assert "ollama" in content.lower(), "docs devem explicar o LLM externo (Ollama)"
