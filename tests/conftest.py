"""Configuração dos testes — usa SQLite em arquivo temporário por segurança."""

import os
import tempfile

_tempdir = tempfile.mkdtemp(prefix="dp-test-")
_db_path = os.path.join(_tempdir, "test.db")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
os.environ["JWT_SECRET"] = "test-secret-with-more-than-32-bytes-length-xyz"

import pytest  # noqa: E402

from app.db.models import Company, Project, ProjectMembership, User  # noqa: E402, F401


@pytest.fixture(autouse=True)
def _fresh_db():
    from app.db.session import Base, engine

    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield