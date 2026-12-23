from ray import serve
from ray.serve._private.http_util import ASGIAppReplicaWrapper

from app import create_app
from config import get_settings
from services.vllm_service import VLLMService

_settings = get_settings()


@serve.deployment(
    name=_settings.deployment_name,
    num_replicas=_settings.num_replicas,
    ray_actor_options={
        "num_cpus": _settings.num_cpus,
        "num_gpus": _settings.num_gpus,
    },
)
class QwenVLLMDeployment(ASGIAppReplicaWrapper):
    """Ray Serve ASGI deployment hosting the Qwen FastAPI and vLLM service."""

    __fastapi_docs_path__ = "/docs"

    def __init__(self) -> None:
        settings = get_settings()
        self.settings = settings
        self.vllm_service = VLLMService(settings)
        app = create_app(settings=settings, vllm_service=self.vllm_service)
        super().__init__(app)


entrypoint = QwenVLLMDeployment.bind()
