"""LoRA adapter management: load, unload."""

from fastapi import APIRouter, Depends, HTTPException

from ..auth import verify_api_key
from ..config import logger
from ..schemas import LoraRequest
from .. import engine as eng

router = APIRouter(prefix="/api/tts/lora", tags=["LoRA"])


@router.post("/load", summary="Load LoRA adapter",
             description="Load a LoRA adapter from HuggingFace. Requires 'standard' mode.")
async def load_lora(req: LoraRequest, _=Depends(verify_api_key)):
    eng.ensure_engine()
    if not hasattr(eng.tts, "load_lora_adapter"):
        raise HTTPException(status_code=400, detail="LoRA not supported in current mode. Use 'standard'.")
    try:
        result = eng.tts.load_lora_adapter(req.lora_repo_id, hf_token=req.hf_token)
        logger.info("LoRA loaded: %s", req.lora_repo_id)
        return {"status": "ok", "loaded": result, "lora_repo": req.lora_repo_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/unload", summary="Unload LoRA adapter",
             description="Restore original model weights.")
async def unload_lora(_=Depends(verify_api_key)):
    eng.ensure_engine()
    if not hasattr(eng.tts, "unload_lora_adapter"):
        raise HTTPException(status_code=400, detail="LoRA not supported in current mode.")
    try:
        result = eng.tts.unload_lora_adapter()
        logger.info("LoRA unloaded")
        return {"status": "ok", "unloaded": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
