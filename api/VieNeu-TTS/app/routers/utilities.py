"""Utility endpoints: URL text extraction."""

from fastapi import APIRouter, Depends, HTTPException

from ..auth import verify_api_key
from ..schemas import UrlExtractRequest

router = APIRouter(prefix="/api/tts", tags=["Utilities"])


@router.post("/extract-url", summary="Extract text from URL",
             description="Extract article text from a web URL for TTS input.")
async def extract_url(req: UrlExtractRequest, _=Depends(verify_api_key)):
    try:
        from vieneu_utils.url_extract import extract_text_from_url
        result = extract_text_from_url(req.url, max_chars=req.max_chars)
        if result["error"]:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
