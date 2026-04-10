"""Engine: health check only. Model is auto-loaded on startup via env vars."""

from fastapi import APIRouter

from .. import engine as eng

router = APIRouter(prefix="/api/tts", tags=["Engine"])


@router.get("/health", summary="Health check")
async def health():
    info = {
        "status": "ok",
        "engine_loaded": eng.model_loaded,
        "mode": eng.current_mode,
        "backbone": eng.current_backbone,
        "codec": eng.current_codec,
    }
    if eng.tts is not None:
        if hasattr(eng.tts, "get_optimization_stats"):
            info["optimization"] = eng.tts.get_optimization_stats()
        if hasattr(eng.tts, "_lora_loaded"):
            info["lora_loaded"] = getattr(eng.tts, "_lora_loaded", False)
            info["lora_repo"] = getattr(eng.tts, "_current_lora_repo", None)
    return info
