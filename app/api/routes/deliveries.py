"""Rotas de entrega: Oracle → Morpheus → Smith → Neo com evidência."""

from fastapi import APIRouter, HTTPException, status

from app.api.deps import CurrentUserDep, DbSessionDep
from app.api.schemas import DeliveryRequest, DeliveryResponse
from app.services import delivery as delivery_service

router = APIRouter(tags=["deliveries"])


@router.post("/projects/{project_id}/deliveries", response_model=DeliveryResponse)
def deliver(
    project_id: str,
    payload: DeliveryRequest,
    current: CurrentUserDep,
    db: DbSessionDep,
) -> DeliveryResponse:
    try:
        return delivery_service.deliver(db, current, project_id, payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from None
