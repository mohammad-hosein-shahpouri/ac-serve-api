from typing import Any, Dict, List, Optional

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    model: str


class ModelCard(BaseModel):
    """OpenAI-compatible model metadata entry."""

    id: str
    object: str = "model"
    created: int
    owned_by: str


class ModelListResponse(BaseModel):
    """OpenAI-compatible list of available models."""

    object: str = "list"
    data: List[ModelCard]


class GenerateResponse(BaseModel):
    """Response payload for the simple text generation endpoint."""

    text: str


class UsageInfo(BaseModel):
    """Token accounting metadata."""

    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class CompletionChoice(BaseModel):
    """Single completion choice."""

    index: int
    text: str
    logprobs: Optional[Dict[str, Any]] = None
    finish_reason: Optional[str] = None


class CompletionResponse(BaseModel):
    """OpenAI-compatible text completion response."""

    id: str
    object: str = "text_completion"
    created: int
    model: str
    choices: List[CompletionChoice]
    usage: UsageInfo


class ChatResponseMessage(BaseModel):
    """Assistant message returned in chat completions."""

    role: str = "assistant"
    content: str


class ChatCompletionChoice(BaseModel):
    """Single chat completion choice."""

    index: int
    message: ChatResponseMessage
    finish_reason: Optional[str] = None


class ChatCompletionResponse(BaseModel):
    """OpenAI-compatible chat completion response."""

    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: UsageInfo
