# syntax=docker/dockerfile:1

# --- Dependency stage ---
FROM rayproject/ray:2.44.1-py311-cpu AS deps

USER root
WORKDIR /build

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-compile uv

ENV UV_PROJECT_ENVIRONMENT="/opt/venv" \
    UV_PYTHON_PREFERENCE="only-system" \
    UV_LINK_MODE="copy" \
    UV_COMPILE_BYTECODE="0"

COPY pyproject.toml pyproject.toml
COPY uv.lock uv.lock
RUN --mount=type=cache,target=/root/.cache/uv \
    # --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    # --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --locked --no-dev --no-install-project

# --- Runtime stage ---
FROM rayproject/ray:2.44.1-py311-cpu AS runtime

USER root
WORKDIR /app

# Install runtime NUMA shared library required by vLLM CPU kernels
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update -qq && \
    apt-get install -y --no-install-recommends libnuma1

# Copy virtual environment and application source (UID 1000 = ray, GID 100 = users in rayproject/ray)
COPY --from=deps --link --chown=1000:100 /opt/venv /opt/venv
COPY --link --chown=1000:100 . /app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH="/app" \
    PYTHONUNBUFFERED="1" \
    PYTHONDONTWRITEBYTECODE="1" \
    TORCH_COMPILE_DISABLE="1" \
    VLLM_TARGET_DEVICE="cpu" \
    VLLM_CPU_KVCACHE_SPACE="2" \
    VLLM_CPU_OMP_THREADS_BIND="nobind"

USER ray

EXPOSE 8000 6379 8265 10001

ENTRYPOINT ["python", "main.py"]
