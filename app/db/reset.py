"""Greenfield schema reset (dev only)."""

from app.config.settings import get_settings
from app.db import models  # noqa: F401  (registra metadata)
from app.db.session import Base, engine


def reset_schema(target_engine) -> None:
    """Drop and recreate every table (greenfield, no data migration)."""
    Base.metadata.drop_all(target_engine)
    Base.metadata.create_all(target_engine)


def reset_database() -> None:
    if get_settings().env != "dev":
        raise RuntimeError("reset de schema permitido apenas em ambiente dev")
    reset_schema(engine)
