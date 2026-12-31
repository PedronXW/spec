"""Entrada do FastAPI."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.deps import CurrentUserDep
from app.api.routes import (
    auth,
    company,
    deliveries,
    demands,
    events,
    projects,
    review_types,
    scim,
    tokens,
)
from app.config.settings import get_settings
from app.db.session import Base, engine, ensure_postgres_columns
from app.integrations.telemetry import setup_telemetry, shutdown_telemetry
from app.services.rbac import NotFound, PermissionDenied


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield
    shutdown_telemetry()


def create_app() -> FastAPI:
    settings = get_settings()
    Base.metadata.create_all(engine)
    ensure_postgres_columns(engine)
    app = FastAPI(title=settings.app_name, version=version("demand-pipeline"), lifespan=lifespan)

    setup_telemetry(app)

    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(NotFound)
    def _not_found(_request: Request, _exc: NotFound) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": "não encontrado"})

    @app.exception_handler(PermissionDenied)
    def _permission_denied(
        _request: Request, _exc: PermissionDenied
    ) -> JSONResponse:
        return JSONResponse(
            status_code=403, content={"detail": "permissão insuficiente"}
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
            "organization_id": current.organization_id,
            "workspace_id": current.workspace_id,
            "organization_role": current.organization_role,
            "workspace_role": current.workspace_role,
        }

    app.include_router(auth.router)
    app.include_router(company.router)
    app.include_router(projects.router)
    app.include_router(demands.router)
    app.include_router(review_types.router)
    app.include_router(events.router)
    app.include_router(tokens.router)
    app.include_router(deliveries.router)
    app.include_router(scim.router)

    return app


app = create_app()