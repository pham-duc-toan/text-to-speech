"""Voice management: list, detail, encode reference."""

import os
import re
import unicodedata
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File

from ..auth import verify_api_key
from .. import engine as eng

router = APIRouter(prefix="/api/tts", tags=["Voices"])

# ── Slug generation ──────────────────────────────────────────────────────────

def _slugify(text: str) -> str:
    """'Bích Ngọc (Nữ - Miền Bắc)' → 'bich-ngoc'"""
    # Strip parenthesized suffix
    text = re.sub(r"\s*\(.*?\)\s*$", "", text).strip()
    # NFD decompose → strip combining marks → lowercase
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    text = text.lower()
    # Replace non-alphanum with dash, collapse
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text


# Cache: slug → original voice key (built lazily)
_slug_map: dict[str, str] = {}


def _build_slug_map():
    _slug_map.clear()
    voices = eng.tts.list_preset_voices()
    for v in voices:
        original = v[1] if isinstance(v, tuple) else v
        name = v[0] if isinstance(v, tuple) else v
        slug = _slugify(name)
        _slug_map[slug] = original


def _resolve_slug(voice_id: str) -> str:
    """Accept both slug ('bich-ngoc') and original key."""
    # Try original first
    try:
        eng.tts.get_preset_voice(voice_id)
        return voice_id
    except Exception:
        pass
    # Try slug
    if not _slug_map:
        _build_slug_map()
    if voice_id in _slug_map:
        return _slug_map[voice_id]
    raise HTTPException(status_code=404, detail=f"Voice '{voice_id}' not found.")


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.get("/voices", summary="List preset voices")
async def list_voices(_=Depends(verify_api_key)):
    eng.ensure_engine()
    try:
        voices = eng.tts.list_preset_voices()
        result = []
        for v in voices:
            original = v[1] if isinstance(v, tuple) else v
            name = v[0] if isinstance(v, tuple) else v
            slug = _slugify(name)
            result.append({"id": slug, "name": name, "key": original})
        # Rebuild slug map
        _build_slug_map()
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/voices/{voice_id}", summary="Get voice detail")
async def get_voice(voice_id: str, _=Depends(verify_api_key)):
    eng.ensure_engine()
    try:
        original = _resolve_slug(voice_id)
        data = eng.tts.get_preset_voice(original)
        codes = data.get("codes")
        return {
            "id": voice_id,
            "name": original,
            "text": data.get("text", ""),
            "codes_length": len(eng.tts.to_list(codes)) if codes is not None else 0,
        }
    except HTTPException:
        raise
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
