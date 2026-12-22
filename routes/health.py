from fastapi import APIRouter, Depends

from config import Settings
from models import HealthResponse
from routes.dependencies import get_app_settings

router = APIRouter(tags=["Health"])


@router.get("/", response_model=HealthResponse, summary="Root health check")
@router.get("/health", response_model=HealthResponse, summary="Service health check")
async def health_check(
    settings: Settings = Depends(get_app_settings),
) -> HealthResponse:
    """Return service status and configured model identifier."""
    return HealthResponse(status="ok", model=settings.model_id)
