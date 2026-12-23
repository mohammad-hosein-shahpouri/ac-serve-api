from ray import serve

from app import create_app
from config import get_settings
from services.vllm_service import VLLMService

_settings = get_settings()
fastapi_app = create_app(settings=_settings)


@serve.deployment(
    name=_settings.deployment_name,
    num_replicas=_settings.num_replicas,
    ray_actor_options={
        "num_cpus": _settings.num_cpus,
        "num_gpus": _settings.num_gpus,
    },
)
@serve.ingress(fastapi_app)
class QwenVLLMDeployment:
    """Ray Serve ingress deployment hosting the Qwen FastAPI and vLLM service."""

    def __init__(self) -> None:
        settings = get_settings()
        self.settings = settings
        self.vllm_service = VLLMService(settings)
        fastapi_app.state.settings = settings
        fastapi_app.state.vllm_service = self.vllm_service


entrypoint = QwenVLLMDeployment.bind()
