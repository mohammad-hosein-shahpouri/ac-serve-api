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
