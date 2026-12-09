"""Configuração dos testes — SQLite temporário + Celery eager + LLM fake."""

import os
import subprocess
import tempfile
from pathlib import Path

_tempdir = tempfile.mkdtemp(prefix="dp-test-")
_db_path = os.path.join(_tempdir, "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
os.environ["JWT_SECRET"] = "test-secret-with-more-than-32-bytes-length-xyz"
os.environ["SCAN_ALLOWED_LOCAL_DIRS"] = _tempdir
os.environ["LLM_PROVIDER"] = "fake"

import pytest  # noqa: E402

from app.db.models import (  # noqa: E402, F401
    Company,
    Demand,
    Job,
    Project,
    ProjectConfig,
    ProjectKnowledgeIndex,
    ProjectMembership,
    User,
)


@pytest.fixture(scope="session", autouse=True)
def target_repo():
    """Cria um repo git de teste em diretório temporário (para testes do scan)."""
    repo_dir = Path(_tempdir) / "target"
    repo_dir.mkdir(parents=True, exist_ok=True)

    (repo_dir / "pyproject.toml").write_text(
        '[project]\nname = "target-app"\nversion = "0.1.0"\ndependencies = ["fastapi>=0.115"]\n'
        '[project.optional-dependencies]\ndev = ["pytest>=8.0"]\n'
    )
    (repo_dir / "README.md").write_text("# Target App\n")
    (repo_dir / "ARCHITECTURE.md").write_text("# Architecture\n")
    src = repo_dir / "src"
    src.mkdir(exist_ok=True)
    (src / "app.py").write_text('print("hello")\n')
    docs = repo_dir / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "spec.md").write_text("# Spec\n")
    specdir = repo_dir / ".spec"
    specdir.mkdir(exist_ok=True)
    (specdir / "constitution.md").write_text("# Constitution\n")

    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo_dir, check=True)
    subprocess.run(["git", "-c", "user.email=t@l", "-c", "user.name=t", "add", "-A"], cwd=repo_dir, check=True)
    subprocess.run(
        ["git", "-c", "user.email=t@l", "-c", "user.name=t", "commit", "-qm", "init"],
        cwd=repo_dir,
        check=True,
    )
    return str(repo_dir)


@pytest.fixture(autouse=True)
def _fresh_db():
    from app.db.session import Base, engine

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _celery_eager():
    """Roda tasks Celery de forma síncrona nos testes (sem Redis)."""
    from app.jobs.celery_app import celery_app

    celery_app.conf.task_always_eager = True
    yield
    celery_app.conf.task_always_eager = False