from typing import TYPE_CHECKING

from fastapi import HTTPException, Request, status

from config import Settings, get_settings

if TYPE_CHECKING:
    from services.vllm_service import VLLMService


def get_app_settings(request: Request) -> Settings:
    """Resolve application settings from app state or environment defaults."""
    settings = getattr(request.app.state, "settings", None)
    return settings if settings is not None else get_settings()


def get_vllm_service(request: Request) -> "VLLMService":
    """Resolve initialized VLLMService instance from FastAPI app state."""
    service = getattr(request.app.state, "vllm_service", None)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Inference engine is not initialized",
        )
    return service
