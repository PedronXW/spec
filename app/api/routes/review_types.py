"""Rotas de ReviewType."""


from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep, DbSessionDep
from app.api.schemas import (
    ReviewTypeCreate,
    ReviewTypeOut,
    ReviewTypeUpdate,
)
from app.services.rbac import PermissionDenied
from app.services.review_type import (
    DuplicateReviewTypeError,
    ReviewTypeNotFound,
    create_review_type,
    delete_review_type,
    list_review_types,
    seed_base_reviews,
    update_review_type,
)

router = APIRouter(prefix="/review-types", tags=["review-types"])


def _out(rt) -> dict:
    return {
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


@router.post("/seed", response_model=list[ReviewTypeOut])
def seed(
    current: CurrentUserDep,
    db: DbSessionDep,
) -> list[dict]:
    if current.company_role not in {"owner", "admin"}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente") from None
    return [_out(rt) for rt in seed_base_reviews(db, current.company_id)]


@router.get("", response_model=list[ReviewTypeOut])
def list_all(
    current: CurrentUserDep,
    db: DbSessionDep,
) -> list[dict]:
    return [_out(rt) for rt in list_review_types(db, current.company_id)]


@router.post("", response_model=ReviewTypeOut)
def create(
    payload: ReviewTypeCreate,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        rt = create_review_type(
            db,
            current,
            slug=payload.slug,
            name=payload.name,
            description=payload.description,
            prompt=payload.prompt,
            blocking_severities=payload.blocking_severities,
            model=payload.model,
            temperature=payload.temperature,
        )
    except PermissionDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente") from None
    except DuplicateReviewTypeError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="slug já existe") from None
    return _out(rt)


@router.put("/{slug}", response_model=ReviewTypeOut)
def update(
    slug: str,
    payload: ReviewTypeUpdate,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        rt = update_review_type(
            db,
            current,
            slug=slug,
            name=payload.name,
            description=payload.description,
            prompt=payload.prompt,
            blocking_severities=payload.blocking_severities,
            model=payload.model,
            temperature=payload.temperature,
            enabled=payload.enabled,
        )
    except PermissionDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente") from None
    except ReviewTypeNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="review type não encontrado") from None
    return _out(rt)


@router.delete("/{slug}", response_model=ReviewTypeOut)
def remove(
    slug: str,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> dict:
    try:
        return delete_review_type(db, current, slug)
    except PermissionDenied:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente") from None
    except ReviewTypeNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="review type não encontrado") from None
