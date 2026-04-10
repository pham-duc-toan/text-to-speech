"""Global TTS engine state and shared helpers."""

import gc
import io
import os
import wave
import tempfile
from pathlib import Path
from typing import Optional

import numpy as np
from fastapi import HTTPException, UploadFile

from .config import logger

# ── Mutable singleton state ──────────────────────────────────────────────────

tts = None
current_mode: str = ""
current_backbone: str = ""
current_codec: str = ""
model_loaded: bool = False


# ── Auto-init from config ────────────────────────────────────────────────────

def init_from_config():
    """Load engine using env-var config. Called once at startup."""
    from .config import (
        MODEL_MODE, MODEL_BACKBONE, MODEL_BACKBONE_DEVICE,
        MODEL_CODEC, MODEL_CODEC_DEVICE, MODEL_DECODER,
        MODEL_ENCODER, MODEL_HF_TOKEN, MODEL_BACKEND,
    )
    init_engine(
        mode=MODEL_MODE,
        backbone_repo=MODEL_BACKBONE or None,
        backbone_device=MODEL_BACKBONE_DEVICE,
        codec_repo=MODEL_CODEC or None,
        codec_device=MODEL_CODEC_DEVICE,
        decoder_repo=MODEL_DECODER or None,
        encoder_repo=MODEL_ENCODER or None,
        hf_token=MODEL_HF_TOKEN or None,
        backend=MODEL_BACKEND,
    )


def init_engine(
    mode: str = "turbo",
    backbone_repo: Optional[str] = None,
    backbone_device: str = "cpu",
    codec_repo: Optional[str] = None,
    codec_device: str = "cpu",
    decoder_repo: Optional[str] = None,
    encoder_repo: Optional[str] = None,
    hf_token: Optional[str] = None,
    memory_util: float = 0.3,
    tp: int = 1,
    enable_prefix_caching: bool = False,
    enable_triton: bool = True,
    backend: str = "standard",
):
    """Initialize or switch the TTS engine."""
    global tts, current_mode, current_backbone, current_codec, model_loaded

    # Cleanup previous
    if tts is not None:
        if hasattr(tts, "close"):
            tts.close()
        tts = None
        cleanup_gpu()

    from vieneu import Vieneu

    kw: dict = {}

    if mode == "turbo":
        if backbone_repo: kw["backbone_repo"] = backbone_repo
        if decoder_repo:  kw["decoder_repo"] = decoder_repo
        if encoder_repo:  kw["encoder_repo"] = encoder_repo
        kw["device"] = backbone_device
        if hf_token: kw["hf_token"] = hf_token

    elif mode == "turbo_gpu":
        if backbone_repo: kw["backbone_repo"] = backbone_repo
        if decoder_repo:  kw["decoder_repo"] = decoder_repo
        kw["device"] = backbone_device
        kw["backend"] = backend
        if hf_token: kw["hf_token"] = hf_token

    elif mode == "standard":
        if backbone_repo: kw["backbone_repo"] = backbone_repo
        kw["backbone_device"] = backbone_device
        if codec_repo: kw["codec_repo"] = codec_repo
        kw["codec_device"] = codec_device
        if hf_token: kw["hf_token"] = hf_token

    elif mode in ("fast", "gpu"):
        if backbone_repo: kw["backbone_repo"] = backbone_repo
        kw["backbone_device"] = backbone_device
        if codec_repo: kw["codec_repo"] = codec_repo
        kw["codec_device"] = codec_device
        kw["memory_util"] = memory_util
        kw["tp"] = tp
        kw["enable_prefix_caching"] = enable_prefix_caching
        kw["enable_triton"] = enable_triton
        if hf_token: kw["hf_token"] = hf_token

    elif mode in ("remote", "api"):
        if backbone_repo: kw["api_base"] = backbone_repo

    elif mode == "xpu":
        if backbone_repo: kw["backbone_repo"] = backbone_repo

    logger.info("Initializing engine: mode=%s", mode)
    tts = Vieneu(mode=mode, **kw)
    current_mode = mode
    current_backbone = backbone_repo or ""
    current_codec = codec_repo or ""
    model_loaded = True
    logger.info("Engine ready: mode=%s", mode)


# ── Guards ────────────────────────────────────────────────────────────────────

def ensure_engine():
    if tts is None or not model_loaded:
        raise HTTPException(status_code=503, detail="Engine not initialized. Call POST /api/tts/init first.")


# ── Voice resolution ─────────────────────────────────────────────────────────

def resolve_voice(voice_id: Optional[str]):
    if not voice_id or tts is None:
        return None
    # Support slug IDs via voices router
    from .routers.voices import _resolve_slug
    try:
        original = _resolve_slug(voice_id)
        return tts.get_preset_voice(original)
    except Exception:
        return None


def build_infer_kwargs(voice_id: Optional[str], ref_text: Optional[str], ref_codes=None) -> dict:
    kw = {}
    if ref_codes is not None:
        kw["ref_codes"] = ref_codes
        if ref_text:
            kw["ref_text"] = ref_text
    elif voice_id:
        voice_data = resolve_voice(voice_id)
        if voice_data:
            kw["voice"] = voice_data
    return kw


# ── Audio encoding ───────────────────────────────────────────────────────────

def save_upload(upload: UploadFile, content: bytes) -> str:
    suffix = Path(upload.filename or "ref.wav").suffix or ".wav"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(content)
    tmp.close()
    return tmp.name


def encode_ref(tmp_path: str):
    ref_codes = tts.encode_reference(tmp_path)
    try:
        import torch
        if isinstance(ref_codes, torch.Tensor):
            ref_codes = ref_codes.cpu().numpy()
    except ImportError:
        pass
    return ref_codes


# ── WAV helpers ──────────────────────────────────────────────────────────────

SAMPLE_RATE = 24000


def wav_bytes(audio: np.ndarray, sr: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        pcm = (audio * 32767).clip(-32768, 32767).astype(np.int16)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


def wav_stream_header(sr: int = SAMPLE_RATE) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.setnframes(100_000_000)
    return buf.getvalue()


def pcm16(chunk: np.ndarray) -> bytes:
    return (chunk * 32767).clip(-32768, 32767).astype(np.int16).tobytes()


# ── GPU cleanup ──────────────────────────────────────────────────────────────

def cleanup_gpu():
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except ImportError:
        pass
