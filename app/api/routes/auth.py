"""Rotas de autenticação."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import CurrentUserDep, DbSessionDep
from app.api.schemas import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
)
from app.config.settings import Settings, get_settings
from app.services.auth import AuthError, AuthService, DuplicateEmailError

router = APIRouter(prefix="/auth", tags=["auth"])


def _require_local(settings: Settings) -> None:
    if settings.auth_provider != "local":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="use Supabase Auth para autenticação",
        )


@router.post("/register", response_model=AuthResponse)
def register(
    payload: RegisterRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    db: DbSessionDep,
) -> dict:
    _require_local(settings)
    try:
        return AuthService(settings, db).register(
            payload.email, payload.password, payload.company_name
        )
    except DuplicateEmailError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email já cadastrado") from None
    except AuthError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    db: DbSessionDep,
) -> dict:
    _require_local(settings)
    try:
        return AuthService(settings, db).login(payload.email, payload.password)
    except AuthError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="credenciais inválidas") from None


@router.post("/refresh", response_model=AuthResponse)
def refresh(
    payload: RefreshRequest,
    settings: Annotated[Settings, Depends(get_settings)],
    db: DbSessionDep,
) -> dict:
    _require_local(settings)
    try:
        return AuthService(settings, db).refresh(payload.refresh_token)
    except AuthError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from None


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current: CurrentUserDep,
    settings: Annotated[Settings, Depends(get_settings)],
    db: DbSessionDep,
) -> dict:
    _require_local(settings)
    try:
        AuthService(settings, db).change_password(
            current.user.id, payload.current_password, payload.new_password
        )
    except AuthError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None
    return {"status": "ok"}