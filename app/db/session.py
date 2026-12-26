"""Sessão e engine SQLAlchemy."""

from collections.abc import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config.settings import get_settings


class Base(DeclarativeBase):
    pass


def _build_engine():
    url = get_settings().database_url
    connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=connect_args)


engine = _build_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)

DEMAND_COLUMNS_SQL = [
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS target_files JSON NOT NULL DEFAULT '[]'::json",
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS kind VARCHAR(20) NOT NULL DEFAULT 'code'",
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS depends_on JSON NOT NULL DEFAULT '[]'::json",
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS blocked_reason TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS spec JSON NOT NULL DEFAULT '{}'::json",
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS spec_approved BOOLEAN NOT NULL DEFAULT false",
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS test_seal VARCHAR(64) NOT NULL DEFAULT ''",
    "ALTER TABLE demands ADD COLUMN IF NOT EXISTS red_evidence JSON NOT NULL DEFAULT '{}'::json",
]

PROJECT_CONFIG_COLUMNS_SQL = [
    "ALTER TABLE project_configs ADD COLUMN IF NOT EXISTS require_spec_approval BOOLEAN NOT NULL DEFAULT false",
    "ALTER TABLE project_configs ADD COLUMN IF NOT EXISTS artifact_language VARCHAR(10) NOT NULL DEFAULT 'en'",
    "ALTER TABLE project_configs ADD COLUMN IF NOT EXISTS capabilities JSON NOT NULL DEFAULT '{}'::json",
]


def ensure_postgres_columns(engine) -> None:
    """Migração idempotente de colunas (no-op fora do Postgres)."""
    if engine.dialect.name != "postgresql":
        return
    with engine.begin() as conn:
        for statement in [*DEMAND_COLUMNS_SQL, *PROJECT_CONFIG_COLUMNS_SQL]:
            conn.execute(text(statement))


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()