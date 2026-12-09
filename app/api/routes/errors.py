"""Helpers de erro para rotas (mapeiam exceções de serviço p/ HTTP)."""

from typing import NoReturn

from fastapi import HTTPException, status

from app.services.rbac import NotFound, PermissionDenied


def raise_rbac_error(e: Exception) -> NoReturn:
    if isinstance(e, PermissionDenied):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="permissão insuficiente") from None
    if isinstance(e, NotFound):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="não encontrado") from None
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from None