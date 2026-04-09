"""Streaming endpoints: stream, stream with clone."""

import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse

from ..auth import verify_api_key
from ..config import logger
from ..schemas import StreamRequest
from .. import engine as eng

router = APIRouter(prefix="/api/tts", tags=["Streaming"])


@router.post("/stream", summary="Stream TTS",
             description="Stream audio chunks as they are generated.")
async def stream(req: StreamRequest, _=Depends(verify_api_key)):
    eng.ensure_engine()
    voice_kw = eng.build_infer_kwargs(req.voice_id, req.ref_text)

    def generate():
        yield eng.wav_stream_header()
        try:
            for chunk in eng.tts.infer_stream(
                text=req.text, temperature=req.temperature, top_k=req.top_k,
                max_chars=req.max_chars, skip_normalize=req.skip_normalize,
                **voice_kw,
            ):
                yield eng.pcm16(chunk)
        except Exception as e:
            logger.error("Stream error: %s", e)

    return StreamingResponse(generate(), media_type="audio/wav")


@router.post("/stream/clone", summary="Stream with voice cloning",
             description="Stream audio using uploaded reference audio.")
async def stream_clone(
    text: str = Form(...),
    ref_audio: UploadFile = File(...),
    ref_text: str = Form(""),
    temperature: float = Form(0.4),
    top_k: int = Form(50),
    max_chars: int = Form(256),
    skip_normalize: bool = Form(False),
    _=Depends(verify_api_key),
):
    eng.ensure_engine()
    content = await ref_audio.read()
    tmp_path = eng.save_upload(ref_audio, content)

    try:
        ref_codes = eng.encode_ref(tmp_path)
    except Exception as e:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise HTTPException(status_code=500, detail=str(e))

    def generate():
        try:
            yield eng.wav_stream_header()
            for chunk in eng.tts.infer_stream(
                text=text, ref_codes=ref_codes,
                ref_text=ref_text if ref_text else None,
                temperature=temperature, top_k=top_k,
                max_chars=max_chars, skip_normalize=skip_normalize,
            ):
                yield eng.pcm16(chunk)
        except Exception as e:
            logger.error("Stream clone error: %s", e)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    return StreamingResponse(generate(), media_type="audio/wav")
