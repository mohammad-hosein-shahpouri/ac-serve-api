from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """Request payload for the simple text generation endpoint."""

    prompt: str = Field(..., description="Input prompt text.")
    max_new_tokens: int = Field(
        default=64, ge=1, le=64, description="Maximum number of tokens to generate."
    )
    temperature: float = Field(
        default=0.7, ge=0.0, le=2.0, description="Sampling temperature."
    )
