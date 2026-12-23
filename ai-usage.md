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
