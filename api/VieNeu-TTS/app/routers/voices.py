"""Voice management: list, detail, encode reference."""

import os
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from ..auth import verify_api_key
from .. import engine as eng

router = APIRouter(prefix="/api/tts", tags=["Voices"])


@router.get("/voices", summary="List preset voices")
async def list_voices(_=Depends(verify_api_key)):
    eng.ensure_engine()
    try:
        voices = eng.tts.list_preset_voices()
        return [
            {"id": v[1], "name": v[0]} if isinstance(v, tuple) else {"id": v, "name": v}
            for v in voices
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/voices/{voice_id}", summary="Get voice detail")
async def get_voice(voice_id: str, _=Depends(verify_api_key)):
    eng.ensure_engine()
    try:
        data = eng.tts.get_preset_voice(voice_id)
        codes = data.get("codes")
        return {
            "id": voice_id,
            "text": data.get("text", ""),
            "codes_length": len(eng.tts.to_list(codes)) if codes is not None else 0,
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/encode", summary="Encode reference audio",
             description="Encode audio to speech codes for reuse across synthesis requests.")
async def encode_reference(
    audio: UploadFile = File(..., description="Audio file to encode"),
    _=Depends(verify_api_key),
):
    eng.ensure_engine()
    tmp_path = None
    try:
        content = await audio.read()
        tmp_path = eng.save_upload(audio, content)
        ref_codes = eng.tts.encode_reference(tmp_path)
        code_list = eng.tts.to_list(ref_codes)
        return {"codes": code_list, "length": len(code_list)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)
