from typing import Optional, TYPE_CHECKING

from fastapi import FastAPI

from config import Settings, get_settings
from routes import health_router, inference_router

if TYPE_CHECKING:
    from services.vllm_service import VLLMService


def create_app(
    settings: Optional[Settings] = None,
    vllm_service: Optional["VLLMService"] = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    resolved_settings = settings or get_settings()

    app = FastAPI(
        title=resolved_settings.app_title,
        version=resolved_settings.app_version,
        description=resolved_settings.app_description,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )
    app.state.settings = resolved_settings
    if vllm_service is not None:
        app.state.vllm_service = vllm_service

    app.include_router(health_router)
    app.include_router(inference_router)
    return app
