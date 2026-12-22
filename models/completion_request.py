from typing import List, Union

from pydantic import BaseModel, Field, field_validator

from config import get_settings


class CompletionRequest(BaseModel):
    """OpenAI-compatible text completion request payload."""

    model: str = Field(
        default_factory=lambda: get_settings().model_id,
        description="Target model identifier.",
    )
    prompt: Union[str, List[str]] = Field(
        ..., description="Prompt string or non-empty list of prompt strings."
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

    @field_validator("prompt")
    @classmethod
    def validate_prompt_not_empty(
        cls, value: Union[str, List[str]]
    ) -> Union[str, List[str]]:
        if isinstance(value, list) and len(value) == 0:
            raise ValueError("prompt list must contain at least one item")
        return value
