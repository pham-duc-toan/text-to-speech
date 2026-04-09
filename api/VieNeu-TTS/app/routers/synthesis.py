"""Synthesis endpoints: synthesize, clone, batch."""

import io
import os
import time

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse

from ..auth import verify_api_key
from ..config import logger
from ..schemas import SynthesizeRequest, BatchRequest
from .. import engine as eng

router = APIRouter(prefix="/api/tts", tags=["Synthesis"])


@router.post("/synthesize", summary="Text to speech",
             description="Convert text to WAV using a preset voice.")
async def synthesize(req: SynthesizeRequest, _=Depends(verify_api_key)):
    eng.ensure_engine()
    voice_kw = eng.build_infer_kwargs(req.voice_id, req.ref_text)
    try:
        t0 = time.time()
        audio = eng.tts.infer(
            text=req.text, temperature=req.temperature, top_k=req.top_k,
            max_chars=req.max_chars, skip_normalize=req.skip_normalize,
            apply_watermark=req.apply_watermark, **voice_kw,
        )
        elapsed = time.time() - t0
        logger.info("Synthesized %d samples in %.2fs", len(audio), elapsed)
        return StreamingResponse(
            io.BytesIO(eng.wav_bytes(audio)),
            media_type="audio/wav",
            headers={
                "X-Inference-Time": f"{elapsed:.3f}",
                "X-Audio-Duration": f"{len(audio) / eng.SAMPLE_RATE:.3f}",
                "Content-Disposition": "attachment; filename=output.wav",
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/synthesize/clone", summary="Voice cloning TTS",
             description="Upload reference audio (3-5s) + optional transcript to clone voice.")
async def synthesize_clone(
    text: str = Form(..., description="Text to synthesize"),
    ref_audio: UploadFile = File(..., description="Reference audio (3-5 seconds)"),
    ref_text: str = Form("", description="Transcript of reference audio"),
    temperature: float = Form(0.4),
    top_k: int = Form(50),
    max_chars: int = Form(256),
    skip_normalize: bool = Form(False),
    apply_watermark: bool = Form(True),
    _=Depends(verify_api_key),
):
    eng.ensure_engine()
    tmp_path = None
    try:
        content = await ref_audio.read()
        tmp_path = eng.save_upload(ref_audio, content)
        ref_codes = eng.encode_ref(tmp_path)

        t0 = time.time()
        audio = eng.tts.infer(
            text=text, ref_codes=ref_codes,
            ref_text=ref_text if ref_text else None,
            temperature=temperature, top_k=top_k, max_chars=max_chars,
            skip_normalize=skip_normalize, apply_watermark=apply_watermark,
        )
        elapsed = time.time() - t0
        logger.info("Clone synthesized %d samples in %.2fs", len(audio), elapsed)
        return StreamingResponse(
            io.BytesIO(eng.wav_bytes(audio)),
            media_type="audio/wav",
            headers={
                "X-Inference-Time": f"{elapsed:.3f}",
                "X-Audio-Duration": f"{len(audio) / eng.SAMPLE_RATE:.3f}",
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.post("/synthesize/batch", summary="Batch TTS",
             description="Synthesize multiple texts, returns combined WAV.")
async def synthesize_batch(req: BatchRequest, _=Depends(verify_api_key)):
    eng.ensure_engine()
    voice_kw = eng.build_infer_kwargs(req.voice_id, req.ref_text)
    try:
        results = eng.tts.infer_batch(
            texts=req.texts, temperature=req.temperature, top_k=req.top_k,
            skip_normalize=req.skip_normalize, apply_watermark=req.apply_watermark,
            **voice_kw,
        )
        from vieneu_utils.core_utils import join_audio_chunks
        combined = join_audio_chunks(results, sr=eng.SAMPLE_RATE, silence_p=0.15) if results else np.array([], dtype=np.float32)
        return StreamingResponse(
            io.BytesIO(eng.wav_bytes(combined)),
            media_type="audio/wav",
            headers={"X-Audio-Duration": f"{len(combined) / eng.SAMPLE_RATE:.3f}"},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
