# AI Usage Log

This document summarizes the files created and modified with AI assistance in this Ansible project.

## Summary of Changes

- Created `.gitignore` with standard ignore patterns for a Python application (bytecode caches, packaging artifacts, virtual environments, `.env` files, test/coverage outputs, linter/type-checker caches, logs, databases, and IDE/OS files).
  - Created: `.gitignore`
  - Modified: `ai-usage.md`
- Converted the monolithic `qwen.py` script into a modular FastAPI + Ray Serve + vLLM application with environment-driven configuration, typed Pydantic request/response schemas, OpenAPI documentation, and a `VLLMService` abstraction.
  - Created: `config.py`, `app.py`, `models/__init__.py`, `models/chat_completion_request.py`, `models/responses.py`, `services/__init__.py`, `services/vllm_service.py`, `routes/__init__.py`, `routes/dependencies.py`, `routes/health.py`, `routes/inference.py`, `deployments/__init__.py`, `deployments/qwen_deployment.py`
  - Modified: `.python-version`, `pyproject.toml`, `main.py`, `models/generate_request.py`, `models/completion_request.py`, `README.md`, `ai-usage.md`
  - Deleted: `qwen.py`
- Added containerization setup (`Dockerfile`, `.dockerignore`) based on `rayproject/ray:2.44.1-py311-cpu` with `libnuma1`, the CPU vLLM wheel, Python dependencies, vLLM CPU environment variables, and non-root `ray` execution, replacing the `initContainers` dependency setup in `01-rayService.yaml`.
  - Created: `Dockerfile`, `.dockerignore`
  - Modified: `README.md`, `ai-usage.md`
- Added Docker Bake configuration (`docker-bake.hcl`) and GitHub Actions workflow (`.github/workflows/docker-publish.yml`) to build and push the `linux/amd64` container image to GitHub Container Registry (`ghcr.io`), updated `.dockerignore` to exclude `.github/` and `docker-bake.hcl`, and documented Bake usage in `README.md`.
  - Created: `docker-bake.hcl`, `.github/workflows/docker-publish.yml`
  - Modified: `.dockerignore`, `README.md`, `ai-usage.md`
- Fixed Ray Serve + vLLM startup and runtime dependency injection issues in `serve-api`:
  - Added `torchvision==0.25.0+cpu` and `torchaudio==2.10.0+cpu` (`linux/x86_64`) to `[tool.uv] override-dependencies` in `pyproject.toml` and regenerated `uv.lock` so `torchvision` and `torchaudio` resolve from `pytorch-cpu` matching `torch==2.10.0+cpu` (resolving `RuntimeError: operator torchvision::nms does not exist`).
  - Constrained `fastapi>=0.115.0,<0.142.0` (`0.141.1`) in `pyproject.toml` and `uv.lock` to avoid FastAPI `0.142+` `NativeTelemetry` (`_thread.lock`).
  - Replaced `@serve.ingress(fastapi_app)` in `deployments/qwen_deployment.py` with `ASGIAppReplicaWrapper` so `create_app` constructs the `FastAPI` instance inside `QwenVLLMDeployment.__init__` on the replica (avoiding `APIRouter` `_thread.lock` `cloudpickle` serialization failures and directly setting `app.state.vllm_service`), and updated `deployments/__init__.py` and `routes/dependencies.py`.
  - Updated `Dockerfile` to copy the `uv` binary from `ghcr.io/astral-sh/uv:0.7.9`, use bind mounts for `pyproject.toml` and `uv.lock` with `uv sync --frozen --no-dev --no-install-project`, and restore `EXPOSE 8000 6379 8265 10001`.
  - Bumped application version to `0.1.2` in `pyproject.toml`, `config.py`, and `uv.lock`.
  - Modified: `pyproject.toml`, `uv.lock`, `config.py`, `Dockerfile`, `deployments/__init__.py`, `deployments/qwen_deployment.py`, `routes/dependencies.py`, `ai-usage.md`
- Created comprehensive Persian project documentation in `docs/` (`docs/README.md`, `docs/architecture.md`, `docs/implementation-process.md`, `docs/technical-decisions.md`, `docs/api-and-operations.md`) and consolidated full documentation (system architecture, implementation process, technical decisions/ADRs, configuration, API reference, and deployment guide) in `README.md`.
  - Created: `docs/README.md`, `docs/architecture.md`, `docs/implementation-process.md`, `docs/technical-decisions.md`, `docs/api-and-operations.md`
  - Modified: `README.md`, `ai-usage.md`
