"""Testes de fumaça da S001 — scaffold e infra base."""

import tomllib
from pathlib import Path

from fastapi.testclient import TestClient

from app.config.settings import Settings

ROOT = Path(__file__).resolve().parents[2]


def _project_config() -> dict:
    with (ROOT / "pyproject.toml").open("rb") as f:
        return tomllib.load(f)


def test_ac001_estrutura_de_pastas_e_pyproject():
    """AC-001: estrutura de pastas app/** e pyproject.toml declara o projeto."""
    assert (ROOT / "pyproject.toml").is_file()

    subdirs = [
        "api/routes",
        "api/schemas",
        "cli",
        "domain",
        "services",
        "repositories",
        "db",
        "pipeline",
        "jobs",
        "runner",
        "integrations",
        "config",
    ]
    for sub in subdirs:
        assert (ROOT / "app" / sub).is_dir(), f"faltou app/{sub}"

    project = _project_config()["project"]
    assert project["name"] == "demand-pipeline"
    assert project["version"]

    packages = _project_config()["tool"]["hatch"]["build"]["targets"]["wheel"]["packages"]
    assert "app" in packages


def test_ac002_settings_pydantic_carrega_env(monkeypatch):
    """AC-002: Settings carrega DATABASE_URL, REDIS_URL, LLM_MODEL, JWT_SECRET, OTEL_SERVICE_NAME."""
    monkeypatch.setenv("DATABASE_URL", "postgresql://test:test@localhost/test")
    monkeypatch.setenv("REDIS_URL", "redis://redis-test:6379/1")
    monkeypatch.setenv("LLM_MODEL", "qwen2.5-coder")
    monkeypatch.setenv("JWT_SECRET", "test-secret")
    monkeypatch.setenv("OTEL_SERVICE_NAME", "demand-pipeline-test")

    settings = Settings()

    assert settings.database_url == "postgresql://test:test@localhost/test"
    assert settings.redis_url == "redis://redis-test:6379/1"
    assert settings.llm_model == "qwen2.5-coder"
    assert settings.jwt_secret == "test-secret"
    assert settings.otel_service_name == "demand-pipeline-test"


def test_ac002_dotenv_example_documenta_variaveis():
    """AC-002: .env.example documenta as variáveis exigidas."""
    example = (ROOT / ".env.example").read_text()
    for key in ["DATABASE_URL", "REDIS_URL", "LLM_MODEL", "JWT_SECRET", "OTEL_SERVICE_NAME"]:
        assert f"{key}=" in example, f"faltou {key} em .env.example"


def test_ac003_health_retorna_200_ok():
    """AC-003: GET /health responde 200 com estado ok."""
    from app.main import app

    client = TestClient(app)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_ac004_pytest_configurado_no_pyproject():
    """AC-004: pytest está configurado no pyproject e aponta para tests/."""
    pytest_options = _project_config()["tool"]["pytest"]["ini_options"]
    assert pytest_options["testpaths"] == ["tests"]
    assert "pythonpath" in pytest_options