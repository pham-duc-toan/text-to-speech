# VieNeu-TTS

VieNeu-TTS is an advanced on-device Vietnamese Text-to-Speech (TTS) system with instant voice cloning and English-Vietnamese bilingual support. It produces 24 kHz audio and supports multiple inference backends (CPU, GPU, remote API).

## Core Capabilities
- Bilingual English-Vietnamese synthesis powered by sea-g2p for phonemization
- Zero-shot voice cloning from 3-5 seconds of reference audio
- Multiple inference modes: Turbo (GGUF/CPU), Fast (LMDeploy/GPU), Standard (PyTorch/GPU), Remote (API client), XPU (Intel GPU)
- Built-in audio watermarking via Perth for AI content identification
- Streaming and batch inference support
- Gradio-based Web UI for interactive use
- Production REST API server (FastAPI + Docker)

## Key Models
- VieNeu-TTS-v2-Turbo: GGUF/ONNX, optimized for CPU/edge, fastest but lower quality
- VieNeu-TTS / VieNeu-TTS-0.3B: PyTorch, GPU, highest quality
- NeuCodec / VieNeu-Codec: Neural audio codecs for encoding/decoding speech tokens

## Voice System
- Preset voices loaded from `voices.json` files (local or HuggingFace repos)
- Custom voice cloning via `encode_reference()` with speaker encoder ONNX model
- Voice embeddings are 128-dim float32 vectors (Turbo) or integer token sequences (Standard/Remote)
