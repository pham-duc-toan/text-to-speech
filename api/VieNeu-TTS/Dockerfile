# ══════════════════════════════════════════════════════════════════════════════
# VieNeu TTS API — Multi-stage Docker build
# ══════════════════════════════════════════════════════════════════════════════
#
# Build context phải là thư mục GỐC project (chứa pyproject.toml, src/, api/)
#
#   docker build -f api/VieNeu-TTS/Dockerfile --target cpu -t vieneu-api:cpu .
#   docker build -f api/VieNeu-TTS/Dockerfile --target gpu -t vieneu-api:gpu .
#
# ══════════════════════════════════════════════════════════════════════════════

# ── Base: CPU ─────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base-cpu

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/root/.cache/huggingface \
    PHONEMIZER_ESPEAK_LIBRARY=/usr/lib/x86_64-linux-gnu/libespeak-ng.so.1 \
    UV_PROJECT_ENVIRONMENT="/opt/venv" \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    espeak-ng libespeak-ng1 git curl build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /workspace

# ── Base: GPU ─────────────────────────────────────────────────────────────────
FROM nvidia/cuda:12.8.0-runtime-ubuntu24.04 AS base-gpu

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/root/.cache/huggingface \
    PHONEMIZER_ESPEAK_LIBRARY=/usr/lib/x86_64-linux-gnu/libespeak-ng.so.1 \
    UV_PROJECT_ENVIRONMENT="/opt/venv" \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    software-properties-common \
    && add-apt-repository ppa:deadsnakes/ppa \
    && apt-get update && apt-get install -y --no-install-recommends \
    python3.12 python3.12-dev \
    espeak-ng libespeak-ng1 git curl wget build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && update-alternatives --install /usr/bin/python3 python3 /usr/bin/python3.12 1 \
    && update-alternatives --install /usr/bin/python  python  /usr/bin/python3.12 1

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /workspace

# ── CPU target ────────────────────────────────────────────────────────────────
FROM base-cpu AS cpu

# Copy toàn bộ project (setuptools cần src/, README_PYPI.md, LICENSE để build vieneu package)
COPY . .

RUN uv sync --no-dev

EXPOSE 5000
ENV VIENEU_HOST=0.0.0.0 \
    VIENEU_PORT=5000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/api/tts/health')" || exit 1

CMD ["uv", "run", "python", "api/VieNeu-TTS/main.py"]

# ── GPU target ────────────────────────────────────────────────────────────────
FROM base-gpu AS gpu

COPY . .

RUN uv sync --no-dev --group gpu

EXPOSE 5000
ENV VIENEU_HOST=0.0.0.0 \
    VIENEU_PORT=5000

HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/api/tts/health')" || exit 1

CMD ["uv", "run", "python", "api/VieNeu-TTS/main.py"]
