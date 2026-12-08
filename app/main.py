"""Entrada do FastAPI."""

from importlib.metadata import version

from fastapi import FastAPI

from app.config.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version=version("demand-pipeline"))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()