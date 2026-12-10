"""Entrada do FastAPI."""

from importlib.metadata import version

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import CurrentUserDep
from app.api.routes import auth, company, demands, projects, review_types
from app.config.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, version=version("demand-pipeline"))

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/users/me")
    def me(current: CurrentUserDep) -> dict:
        return {
            "id": current.id,
            "email": current.email,
            "company_id": current.company_id,
            "company_role": current.company_role,
        }

    app.include_router(auth.router)
    app.include_router(company.router)
    app.include_router(projects.router)
    app.include_router(demands.router)
    app.include_router(review_types.router)

    return app


app = create_app()