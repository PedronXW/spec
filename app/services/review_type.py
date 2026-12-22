"""Serviço de ReviewType (CRUD + seed das bases)."""

from typing import cast

from app.db.models import ReviewType
from app.db.session import SessionLocal
from app.repositories.review_type import ReviewTypeRepository
from app.services.rbac import PermissionDenied

_BASE_REVIEWS: list[dict[str, object]] = [
    {
        "slug": "security",
        "name": "Security Review",
        "description": "Revisa vulnerabilidades de segurança (auth, injeção, etc.).",
        "prompt": "Revise o código por vulnerabilidades de segurança.",
        "blocking_severities": ["critical", "high"],
    },
    {
        "slug": "performance",
        "name": "Performance Review",
        "description": "Revisa gargalos de performance e N+1.",
        "prompt": "Revise o código por problemas de performance.",
        "blocking_severities": ["critical", "high"],
    },
    {
        "slug": "correctness",
        "name": "Correctness Review",
        "description": "Revisa bugs, edge cases e lógica.",
        "prompt": "Revise o código por bugs e erros de lógica.",
        "blocking_severities": ["critical", "high"],
    },
    {
        "slug": "quality",
        "name": "Code Quality Review",
        "description": "Revisa convenções, legibilidade e arquitetura.",
        "prompt": "Revise o código por qualidade e aderência a convenções.",
        "blocking_severities": [],
    },
    {
        "slug": "tests",
        "name": "Tests Review",
        "description": "Revisa cobertura e qualidade dos testes.",
        "prompt": "Revise os testes por cobertura e qualidade.",
        "blocking_severities": ["high"],
    },
    {
        "slug": "compat",
        "name": "Compatibility Review",
        "description": "Revisa compatibilidade retroativa de contratos/API.",
        "prompt": "Revise o código por quebras de compatibilidade.",
        "blocking_severities": ["high"],
    },
    {
        "slug": "product",
        "name": "Product Review",
        "description": "Revisa aderência ao produto e requisitos.",
        "prompt": "Revise a mudança por aderência ao produto e requisitos.",
        "blocking_severities": ["critical", "high"],
    },
    {
        "slug": "design",
        "name": "Design Review",
        "description": "Revisa decisões de design e arquitetura.",
        "prompt": "Revise a mudança por decisões de design/arquitetura.",
        "blocking_severities": ["critical", "high"],
    },
]


def seed_base_reviews(company_id: str) -> list[ReviewType]:
    """Cria os 8 ReviewTypes base da empresa (idempotente). Retorna os tipos base."""
    with SessionLocal() as db:
        repo = ReviewTypeRepository(db)
        created: list[ReviewType] = []
        for spec in _BASE_REVIEWS:
            slug = str(spec["slug"])
            existing = repo.get_by_slug(company_id, slug)
            if existing is None:
                rt = repo.create(
                    company_id=company_id,
                    slug=slug,
                    name=str(spec["name"]),
                    description=str(spec["description"]),
                    prompt=str(spec["prompt"]),
                    blocking_severities=cast(list[str], spec["blocking_severities"]),
                    is_base=True,
                )
                created.append(rt)
            else:
                created.append(existing)
        db.commit()
        return created


def list_review_types(company_id: str) -> list[ReviewType]:
    with SessionLocal() as db:
        return ReviewTypeRepository(db).list_all(company_id)


def create_review_type(
    actor,
    slug: str,
    name: str,
    description: str,
    prompt: str,
    blocking_severities: list[str],
    model: str | None = None,
    temperature: float = 0.0,
) -> ReviewType:
    from app.services.rbac import can_manage_review_types

    if not can_manage_review_types(actor):
        raise PermissionDenied()

    with SessionLocal() as db:
        repo = ReviewTypeRepository(db)
        if repo.get_by_slug(actor.company_id, slug) is not None:
            raise DuplicateReviewTypeError()
        rt = repo.create(
            company_id=actor.company_id,
            slug=slug,
            name=name,
            description=description,
            prompt=prompt,
            blocking_severities=blocking_severities,
            model=model,
            temperature=temperature,
            is_base=False,
        )
        db.commit()
        return rt


def update_review_type(
    actor,
    slug: str,
    name: str | None = None,
    description: str | None = None,
    prompt: str | None = None,
    blocking_severities: list[str] | None = None,
    model: str | None = None,
    temperature: float | None = None,
    enabled: bool | None = None,
) -> ReviewType:
    from app.services.rbac import can_manage_review_types

    if not can_manage_review_types(actor):
        raise PermissionDenied()

    with SessionLocal() as db:
        repo = ReviewTypeRepository(db)
        rt = repo.get_by_slug(actor.company_id, slug)
        if rt is None:
            raise ReviewTypeNotFound()
        if name is not None:
            rt.name = name
        if description is not None:
            rt.description = description
        if prompt is not None:
            rt.prompt = prompt
        if blocking_severities is not None:
            rt.blocking_severities = blocking_severities
        if model is not None:
            rt.model = model
        if temperature is not None:
            rt.temperature = temperature
        if enabled is not None:
            rt.enabled = enabled
        db.commit()
        return rt


def delete_review_type(actor, slug: str) -> dict:
    """Remove um ReviewType da empresa e limpa o slug órfão dos ProjectConfig."""
    from sqlalchemy import select

    from app.db.models import Project, ProjectConfig
    from app.services.rbac import can_manage_review_types

    if not can_manage_review_types(actor):
        raise PermissionDenied()

    with SessionLocal() as db:
        repo = ReviewTypeRepository(db)
        rt = repo.get_by_slug(actor.company_id, slug)
        if rt is None:
            raise ReviewTypeNotFound()

        result = {
            "company_id": rt.company_id,
            "slug": rt.slug,
            "name": rt.name,
            "description": rt.description,
            "prompt": rt.prompt,
            "blocking_severities": list(rt.blocking_severities or []),
            "model": rt.model,
            "temperature": rt.temperature,
            "is_base": rt.is_base,
            "enabled": rt.enabled,
        }

        configs = db.scalars(
            select(ProjectConfig)
            .join(Project, ProjectConfig.project_id == Project.id)
            .where(Project.company_id == actor.company_id)
        ).all()
        for cfg in configs:
            if cfg.review_slugs and slug in cfg.review_slugs:
                cfg.review_slugs = [s for s in cfg.review_slugs if s != slug]

        db.delete(rt)
        db.commit()
        return result


class DuplicateReviewTypeError(Exception):
    pass


class ReviewTypeNotFound(Exception):
    pass