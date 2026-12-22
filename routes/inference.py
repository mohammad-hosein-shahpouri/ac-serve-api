from typing import TYPE_CHECKING

from fastapi import APIRouter, Depends

from models import (
    ChatCompletionRequest,
    ChatCompletionResponse,
    CompletionRequest,
    CompletionResponse,
    GenerateRequest,
    GenerateResponse,
    ModelListResponse,
)
from routes.dependencies import get_vllm_service

if TYPE_CHECKING:
    from services.vllm_service import VLLMService

router = APIRouter(tags=["Inference"])


@router.get("/v1/models", response_model=ModelListResponse, summary="List models")
async def list_models(
    service: "VLLMService" = Depends(get_vllm_service),
) -> ModelListResponse:
    """Return OpenAI-compatible list of available models."""
    return service.list_models()


@router.post("/generate", response_model=GenerateResponse, summary="Generate text")
async def generate_text(
    payload: GenerateRequest,
    service: "VLLMService" = Depends(get_vllm_service),
) -> GenerateResponse:
    """Generate text from a raw prompt."""
    return await service.generate(payload)


@router.post(
    "/v1/completions",
    response_model=CompletionResponse,
    summary="Create text completion",
)
async def create_completion(
    payload: CompletionRequest,
    service: "VLLMService" = Depends(get_vllm_service),
) -> CompletionResponse:
    """OpenAI-compatible text completion endpoint."""
    return await service.complete(payload)


@router.post(
    "/v1/chat/completions",
    response_model=ChatCompletionResponse,
    summary="Create chat completion",
)
async def create_chat_completion(
    payload: ChatCompletionRequest,
    service: "VLLMService" = Depends(get_vllm_service),
) -> ChatCompletionResponse:
    """OpenAI-compatible chat completion endpoint."""
    return await service.chat_complete(payload)
