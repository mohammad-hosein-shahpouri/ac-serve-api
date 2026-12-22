from typing import List

from pydantic import BaseModel, Field

from config import get_settings


class ChatMessage(BaseModel):
    """Single message in a chat conversation."""

    role: str = Field(..., min_length=1, description="Role of the message author.")
    content: str = Field(..., description="Message content.")


class ChatCompletionRequest(BaseModel):
    """OpenAI-compatible chat completion request payload."""

    model: str = Field(
        default_factory=lambda: get_settings().model_id,
        description="Target model identifier.",
    )
    messages: List[ChatMessage] = Field(
        ..., min_length=1, description="Conversation messages."
    )
    max_tokens: int = Field(
        default=64, ge=1, le=512, description="Maximum number of tokens to generate."
    )
    temperature: float = Field(
        default=0.7, ge=0.0, le=2.0, description="Sampling temperature."
    )
    top_p: float = Field(
        default=1.0, gt=0.0, le=1.0, description="Nucleus sampling probability."
    )
