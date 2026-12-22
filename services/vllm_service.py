import time
import uuid

from transformers import AutoTokenizer
from vllm import AsyncEngineArgs, AsyncLLMEngine, SamplingParams

from config import Settings
from models import (
    ChatCompletionChoice,
    ChatCompletionRequest,
    ChatCompletionResponse,
    ChatResponseMessage,
    CompletionChoice,
    CompletionRequest,
    CompletionResponse,
    GenerateRequest,
    GenerateResponse,
    ModelCard,
    ModelListResponse,
    UsageInfo,
)


class VLLMService:
    """Service wrapping HuggingFace tokenizer and vLLM AsyncLLMEngine."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.tokenizer = AutoTokenizer.from_pretrained(settings.model_id)
        engine_args = AsyncEngineArgs(
            model=settings.model_id,
            dtype=settings.dtype,
            enforce_eager=settings.enforce_eager,
            max_model_len=settings.max_model_len,
        )
        self.engine = AsyncLLMEngine.from_engine_args(engine_args)

    async def _run_vllm(self, prompt: str, sampling_params: SamplingParams):
        request_id = str(uuid.uuid4())
        final_output = None
        async for request_output in self.engine.generate(
            prompt, sampling_params, request_id
        ):
            final_output = request_output

        if final_output is None or not final_output.outputs:
            raise RuntimeError("vLLM engine produced no output")
        return final_output

    @staticmethod
    def _build_usage(output, choice) -> UsageInfo:
        prompt_tokens = len(output.prompt_token_ids or [])
        completion_tokens = len(choice.token_ids)
        return UsageInfo(
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
        )

    def list_models(self) -> ModelListResponse:
        return ModelListResponse(
            data=[
                ModelCard(
                    id=self.settings.model_id,
                    created=int(time.time()),
                    owned_by=self.settings.model_owned_by,
                )
            ]
        )

    async def generate(self, req: GenerateRequest) -> GenerateResponse:
        sampling_params = SamplingParams(
            max_tokens=req.max_new_tokens,
            temperature=req.temperature,
        )
        output = await self._run_vllm(req.prompt, sampling_params)
        return GenerateResponse(text=output.outputs[0].text)

    async def complete(self, req: CompletionRequest) -> CompletionResponse:
        prompt_text = req.prompt[0] if isinstance(req.prompt, list) else req.prompt
        sampling_params = SamplingParams(
            max_tokens=req.max_tokens,
            temperature=req.temperature,
            top_p=req.top_p,
        )
        output = await self._run_vllm(prompt_text, sampling_params)
        choice = output.outputs[0]
        return CompletionResponse(
            id=f"cmpl-{uuid.uuid4().hex}",
            created=int(time.time()),
            model=req.model,
            choices=[
                CompletionChoice(
                    index=0,
                    text=choice.text,
                    logprobs=None,
                    finish_reason=choice.finish_reason,
                )
            ],
            usage=self._build_usage(output, choice),
        )

    async def chat_complete(
        self, req: ChatCompletionRequest
    ) -> ChatCompletionResponse:
        formatted_prompt = self.tokenizer.apply_chat_template(
            [m.model_dump() for m in req.messages],
            tokenize=False,
            add_generation_prompt=True,
        )
        sampling_params = SamplingParams(
            max_tokens=req.max_tokens,
            temperature=req.temperature,
            top_p=req.top_p,
        )
        output = await self._run_vllm(formatted_prompt, sampling_params)
        choice = output.outputs[0]
        return ChatCompletionResponse(
            id=f"chatcmpl-{uuid.uuid4().hex}",
            created=int(time.time()),
            model=req.model,
            choices=[
                ChatCompletionChoice(
                    index=0,
                    message=ChatResponseMessage(content=choice.text),
                    finish_reason=choice.finish_reason,
                )
            ],
            usage=self._build_usage(output, choice),
        )
