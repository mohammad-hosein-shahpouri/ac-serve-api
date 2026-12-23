from typing import Any, Optional, TYPE_CHECKING

from fastapi import HTTPException, Request, status

from config import Settings, get_settings

if TYPE_CHECKING:
    from services.vllm_service import VLLMService


def _get_replica_attr(attr_name: str) -> Optional[Any]:
    """Read an attribute from the active Ray Serve replica when running under Serve."""
    try:
        from ray import serve

        servable = serve.get_replica_context().servable_object
    except Exception:
        return None
    return getattr(servable, attr_name, None)


def get_app_settings(request: Request) -> Settings:
    """Resolve application settings from app state, Ray replica, or environment defaults."""
    settings = getattr(request.app.state, "settings", None)
    if settings is None:
        settings = _get_replica_attr("settings")
        if settings is not None:
            request.app.state.settings = settings
    return settings if settings is not None else get_settings()


def get_vllm_service(request: Request) -> "VLLMService":
    """Resolve initialized VLLMService instance from app state or Ray replica."""
    service = getattr(request.app.state, "vllm_service", None)
    if service is None:
        service = _get_replica_attr("vllm_service")
        if service is not None:
            request.app.state.vllm_service = service
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Inference engine is not initialized",
        )
    return service
