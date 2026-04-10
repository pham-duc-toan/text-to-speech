# Tech Stack & Build System

## Language & Runtime
- Python >= 3.10 (3.12 recommended)
- Package manager: `uv` (primary), pip (fallback for PyPI installs)
- Build backend: setuptools with pyproject.toml

## Core Dependencies
- `sea-g2p`: Vietnamese/bilingual text normalization and grapheme-to-phoneme
- `llama-cpp-python==0.3.16`: GGUF model inference for Turbo CPU mode
- `onnxruntime`: ONNX codec decoder/encoder inference
- `numpy`, `soundfile`, `librosa`: Audio processing
- `gradio>=5.49.1`: Web UI
- `perth>=0.2.0`: Audio watermarking
- `huggingface_hub`: Model downloading and caching
- `PyYAML`, `requests`, `tqdm`

## Optional GPU Dependencies (group: gpu)
- `torch`, `torchaudio`: PyTorch backends
- `neucodec>=0.0.4`: Neural audio codec (PyTorch)
- `lmdeploy`: GPU-accelerated LLM serving (Linux/Windows only)
- `triton` / `triton-windows`: Kernel compilation for codec optimization
- `transformers`, `accelerate`: HuggingFace model loading (macOS fallback)

## API Server
- `FastAPI` + `uvicorn`: REST API framework
- Middleware: CORS, request logging, rate limiting, API key auth
- Docker Compose with CPU and GPU profiles

## Testing
- `pytest` with `pytest-asyncio`
- pythonpath configured to `src` in pyproject.toml
- Tests mock heavy dependencies (torch, llama_cpp, neucodec, etc.)

## Common Commands

```bash
# Environment setup
uv sync                    # Minimal (Turbo/CPU)
uv sync --group gpu        # Full (GPU/Standard)

# Run Web UI
uv run vieneu-web

# Run tests
uv run pytest

# Check system prerequisites
make check

# API server (Docker)
make api-up                # CPU mode
make api-up-gpu            # GPU mode
make api-down              # Stop
make api-logs              # Tail logs

# Docker serve (LMDeploy remote)
make docker-build-serve
make docker-push-serve

# Clean
make clean                 # Remove .venv, __pycache__, .pytest_cache
```
