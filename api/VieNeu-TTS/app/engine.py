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

# ── Mutable singleton state ──────────────────────────────────────────────────

tts = None
current_mode: str = ""
current_backbone: str = ""
current_codec: str = ""
model_loaded: bool = False


# ── Guards ────────────────────────────────────────────────────────────────────

def ensure_engine():
    if tts is None or not model_loaded:
        raise HTTPException(status_code=503, detail="Engine not initialized. Call POST /api/tts/init first.")


# ── Voice resolution ─────────────────────────────────────────────────────────

def resolve_voice(voice_id: Optional[str]):
    if not voice_id or tts is None:
        return None
    try:
        return tts.get_preset_voice(voice_id)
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
