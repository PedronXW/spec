"""Configuração dos testes — SQLite temporário + target_repo."""

import os
import subprocess
import tempfile
import uuid
from pathlib import Path

_tempdir = tempfile.mkdtemp(prefix="dp-test-")
_db_path = os.path.join(_tempdir, "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
os.environ["JWT_SECRET"] = "test-secret-with-more-than-32-bytes-length-xyz"
os.environ["SCAN_ALLOWED_LOCAL_DIRS"] = _tempdir
os.environ["LLM_PROVIDER"] = "fake"
os.environ["GITHUB_PROVIDER"] = "local"
os.environ["GITHUB_TOKEN"] = "test-token"
os.environ["TELEMETRY_ENABLED"] = "false"

import pytest  # noqa: E402

from app.db.models import (  # noqa: E402, F401
    Company,
    Demand,
    Job,
    Project,
    ProjectConfig,
    ProjectKnowledgeIndex,
    ProjectMembership,
    ReviewType,
    User,
)


@pytest.fixture
def target_repo():
    repo_dir = Path(_tempdir) / f"target-{uuid.uuid4().hex[:8]}"
    repo_dir.mkdir(parents=True, exist_ok=True)
    (repo_dir / "pyproject.toml").write_text(
        '[project]\nname="t"\nversion="0.1.0"\ndependencies=["fastapi"]\n'
        '[project.optional-dependencies]\ndev=["pytest"]\n'
    )
    (repo_dir / "README.md").write_text("# T\n")
    (repo_dir / "ARCHITECTURE.md").write_text("# Arch\n")
    src = repo_dir / "src"
    src.mkdir(exist_ok=True)
    (src / "app.py").write_text('print("hi")\n')
    docs = repo_dir / "docs"
    docs.mkdir(exist_ok=True)
    (docs / "spec.md").write_text("# spec\n")
    specdir = repo_dir / ".spec"
    specdir.mkdir(exist_ok=True)
    (specdir / "constitution.md").write_text("# c\n")
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=repo_dir, check=True)
    subprocess.run(["git", "-c", "user.email=t@l", "-c", "user.name=t", "add", "-A"], cwd=repo_dir, check=True)
    subprocess.run(["git", "-c", "user.email=t@l", "-c", "user.name=t", "commit", "-qm", "i"], cwd=repo_dir, check=True)
    return str(repo_dir)


@pytest.fixture(autouse=True)
def _fresh_db():
    from app.db.session import Base, engine

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _celery_eager():
    from app.jobs.celery_app import celery_app

    celery_app.conf.task_always_eager = True
    yield
    celery_app.conf.task_always_eager = False