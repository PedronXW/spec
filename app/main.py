"""Entrada do FastAPI."""

from importlib.metadata import version

from fastapi import FastAPI

from app.api.routes import auth, company, demands, projects, review_types
from app.config.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version=version("demand-pipeline"))

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(auth.router)
    app.include_router(company.router)
    app.include_router(projects.router)
    app.include_router(demands.router)
    app.include_router(review_types.router)

    return app


app = create_app()