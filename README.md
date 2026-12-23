# Serve API

OpenAI-compatible LLM inference API built with **FastAPI**, **Ray Serve**, and **vLLM**, serving `Qwen/Qwen2.5-0.5B-Instruct` by default.

## Project Structure

```text
.
├── app.py                              # FastAPI app factory and OpenAPI setup
├── config.py                           # Environment-backed application settings
├── main.py                             # Ray Serve entrypoint and local runner
├── pyproject.toml                      # Project metadata and dependencies
├── deployments/
│   ├── __init__.py
│   └── qwen_deployment.py              # Ray Serve deployment with FastAPI ingress
├── models/
│   ├── __init__.py
│   ├── chat_completion_request.py      # Chat completion request schema
│   ├── completion_request.py           # Text completion request schema
│   ├── generate_request.py             # Raw generation request schema
│   └── responses.py                    # Typed OpenAI & health response schemas
├── routes/
│   ├── __init__.py
│   ├── dependencies.py                 # FastAPI request dependencies
│   ├── health.py                       # / and /health endpoints
│   └── inference.py                    # /v1/models, /generate, /v1/completions, /v1/chat/completions
└── services/
    ├── __init__.py
    └── vllm_service.py                 # AsyncLLMEngine & tokenizer wrapper
```

## Requirements

- Linux environment (required by `vllm` / `ray[serve]`)
- Python `>=3.11,<3.12` (`linux/x86_64` target for CPU vLLM wheel)
- [`uv`](https://docs.astral.sh/uv/) or `pip`

## Installation

```bash
uv sync
```

## Configuration

All settings can be overridden via environment variables:

| Variable | Default | Description |
| --- | --- | --- |
| `APP_TITLE` | `Qwen Serve API` | FastAPI OpenAPI title |
| `APP_VERSION` | `0.1.0` | FastAPI OpenAPI version |
| `MODEL_ID` | `Qwen/Qwen2.5-0.5B-Instruct` | HuggingFace model ID |
| `MODEL_OWNED_BY` | `qwen` | Owner reported in `/v1/models` |
| `VLLM_DTYPE` | `bfloat16` | vLLM weight dtype |
| `VLLM_ENFORCE_EAGER` | `true` | Disable CUDA graph capture when `true` |
| `VLLM_MAX_MODEL_LEN` | `2048` | Maximum sequence length |
| `DEPLOYMENT_NAME` | `qwen_vllm_deployment` | Ray Serve deployment name |
| `RAY_NUM_REPLICAS` | `1` | Number of Ray Serve replicas |
| `RAY_NUM_CPUS` | `4` | CPUs allocated per replica |
| `RAY_NUM_GPUS` | `0` | GPUs allocated per replica |
| `SERVE_HOST` | `0.0.0.0` | Ray Serve HTTP listen host |
| `SERVE_PORT` | `8000` | Ray Serve HTTP listen port |

## Running the Service

Using Ray Serve CLI (recommended):

```bash
uv run serve run main:entrypoint
```

Or run directly via Python:

```bash
uv run python main.py
```

## Docker

Build the CPU image (based on `rayproject/ray:2.44.1-py311-cpu` with dependencies installed via `uv sync --locked` and `libnuma1` preinstalled):

```bash
docker build -t serve-api:latest .
```

Or build using Docker Bake (defaults to `ghcr.io/mohammad-hosein-shahpouri/ac-serve-api:latest` for `linux/amd64`):

```bash
docker buildx bake
```

Images are also built and pushed to GitHub Container Registry (`ghcr.io`) automatically via [`.github/workflows/docker-publish.yml`](.github/workflows/docker-publish.yml) on every commit push (and pull requests as build-only checks), tagged using `uv version --short`.

Run the container locally:

```bash
docker run --rm -p 8000:8000 -p 8265:8265 serve-api:latest
```

When using this image in Kubernetes `RayService` (instead of an `install-deps` initContainer and mounted ConfigMap), point `ray-head` to `serve-api:latest` and set `import_path: main:entrypoint` in `serveConfigV2`.

Once running:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## API Endpoints

- `GET /` and `GET /health` — Health status and active model ID
- `GET /v1/models` — OpenAI-compatible model listing
- `POST /generate` — Simple prompt generation (`prompt`, `max_new_tokens`, `temperature`)
- `POST /v1/completions` — OpenAI-compatible text completions
- `POST /v1/chat/completions` — OpenAI-compatible chat completions using the model chat template
