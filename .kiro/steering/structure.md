# Project Structure

```
VieNeu-TTS/
├── src/
│   ├── vieneu/                  # Main SDK package
│   │   ├── __init__.py          # Exports Vieneu factory function
│   │   ├── factory.py           # Factory function — dispatches mode to backend class
│   │   ├── base.py              # BaseVieneuTTS — abstract base with shared logic (voice mgmt, codec, watermark, decoding)
│   │   ├── turbo.py             # TurboVieNeuTTS (GGUF/CPU) + TurboGPUVieNeuTTS (LMDeploy/transformers)
│   │   ├── fast.py              # FastVieNeuTTS — GPU via LMDeploy
│   │   ├── standard.py          # VieNeuTTS — full PyTorch GPU backend
│   │   ├── remote.py            # RemoteVieNeuTTS — API client for remote LMDeploy server
│   │   ├── core_xpu.py          # XPUVieNeuTTS — Intel GPU backend
│   │   ├── serve.py             # CLI entrypoint for LMDeploy remote server (vieneu-serve)
│   │   ├── utils.py             # Shared utilities (device normalization, overlap-add, speech token extraction)
│   │   └── assets/
│   │       ├── voices.json      # Default preset voice definitions
│   │       └── samples/         # Pre-encoded voice samples (.pt, .txt, .wav)
│   └── vieneu_utils/            # Standalone utility package
│       ├── phonemize_text.py    # Phonemization via sea-g2p (singleton pipeline, caching, batch support)
│       ├── core_utils.py        # Text chunking (v1 raw text, v2 phoneme-aware), audio joining, PhoneChunk dataclass
│       └── url_extract.py       # URL extraction utilities
├── api/
│   └── VieNeu-TTS/              # FastAPI REST API server
│       ├── main.py              # Uvicorn entrypoint
│       ├── app/
│       │   ├── __init__.py      # create_app() factory
│       │   ├── config.py        # Env-based config (auth keys, rate limits, logging)
│       │   ├── auth.py          # API key authentication
│       │   ├── engine.py        # TTS engine singleton
│       │   ├── middleware.py     # Request logging + rate limiting middleware
│       │   ├── schemas.py       # Pydantic request/response models
│       │   └── routers/         # API route handlers (voices, synthesis, etc.)
│       ├── Dockerfile           # Multi-stage: cpu and gpu targets
│       └── docker-compose.yml   # CPU and GPU profiles, shared config via x-common anchor
├── tests/                       # pytest test suite
│   ├── test_factory.py          # Factory dispatch tests (mocked backends)
│   ├── test_utils.py            # Unit tests for text splitting, audio joining, OLA, token extraction
│   ├── test_engine_*.py         # Per-backend engine tests (turbo, fast, standard, remote)
│   └── test_base_utils.py       # Base class utility tests
├── finetune/                    # LoRA fine-tuning scripts and configs
├── examples/                    # Usage examples and reference audio samples
├── docker/
│   └── Dockerfile.serve         # Docker image for LMDeploy remote server
├── docs/                        # Documentation (deployment, Makefile usage, custom models)
├── pyproject.toml               # Project metadata, dependencies, uv config, build system
├── config.yaml                  # Runtime config (backbone/codec options, text limits)
├── Makefile                     # Dev commands (setup, check, api, docker, clean)
└── .env.example                 # Environment variable template for Docker/API
```

## Architecture Patterns

- **Factory pattern**: `Vieneu(mode=...)` in `factory.py` dispatches to the correct backend class via match-case
- **Abstract base class**: All backends inherit `BaseVieneuTTS` which provides voice management, codec loading, watermarking, prompt formatting, and audio decoding
- **Lazy imports**: Heavy dependencies (torch, lmdeploy, llama_cpp) are imported inside methods/branches to keep the base package lightweight
- **Singleton utilities**: Phonemizer and G2P instances are module-level singletons with LRU caching
- **Two text-splitting strategies**: v1 (`split_text_into_chunks`) for raw text, v2 (`split_into_chunks_v2`) for phoneme strings with sentence-boundary awareness
- **App factory**: API uses `create_app()` pattern for FastAPI with layered middleware
- **Config from env**: API server config is driven entirely by environment variables
