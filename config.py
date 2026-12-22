from functools import lru_cache
import os

from pydantic import BaseModel, Field


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Settings(BaseModel):
    """Application, vLLM engine, and Ray Serve deployment settings."""

    app_title: str = "Qwen Serve API"
    app_version: str = "0.1.0"
    app_description: str = (
        "OpenAI-compatible text and chat completion API powered by Ray Serve and vLLM."
    )

    model_id: str = "Qwen/Qwen2.5-0.5B-Instruct"
    model_owned_by: str = "qwen"
    dtype: str = "bfloat16"
    enforce_eager: bool = True
    max_model_len: int = Field(default=2048, ge=1)

    deployment_name: str = "qwen_vllm_deployment"
    num_replicas: int = Field(default=1, ge=1)
    num_cpus: float = Field(default=4.0, gt=0)
    num_gpus: float = Field(default=0.0, ge=0)

    host: str = "0.0.0.0"
    port: int = Field(default=8000, ge=1, le=65535)

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            app_title=os.getenv("APP_TITLE", "Qwen Serve API"),
            app_version=os.getenv("APP_VERSION", "0.1.0"),
            model_id=os.getenv("MODEL_ID", "Qwen/Qwen2.5-0.5B-Instruct"),
            model_owned_by=os.getenv("MODEL_OWNED_BY", "qwen"),
            dtype=os.getenv("VLLM_DTYPE", "bfloat16"),
            enforce_eager=_env_bool("VLLM_ENFORCE_EAGER", True),
            max_model_len=int(os.getenv("VLLM_MAX_MODEL_LEN", "2048")),
            deployment_name=os.getenv("DEPLOYMENT_NAME", "qwen_vllm_deployment"),
            num_replicas=int(os.getenv("RAY_NUM_REPLICAS", "1")),
            num_cpus=float(os.getenv("RAY_NUM_CPUS", "4")),
            num_gpus=float(os.getenv("RAY_NUM_GPUS", "0")),
            host=os.getenv("SERVE_HOST", "0.0.0.0"),
            port=int(os.getenv("SERVE_PORT", "8000")),
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings loaded from environment variables."""
    return Settings.from_env()
