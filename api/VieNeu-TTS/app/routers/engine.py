"""Engine management: health, init, cleanup, shutdown."""

from fastapi import APIRouter, Depends, HTTPException

from ..auth import verify_api_key
from ..config import logger
from ..schemas import InitRequest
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


@router.post("/init", summary="Initialize engine",
             description="Load TTS model. Modes: turbo, turbo_gpu, standard, fast, remote, xpu")
async def init_engine(req: InitRequest, _=Depends(verify_api_key)):
    try:
        if eng.tts is not None:
            if hasattr(eng.tts, "close"):
                eng.tts.close()
            eng.tts = None
            eng.cleanup_gpu()

        from vieneu import Vieneu

        mode = req.mode
        kw: dict = {}

        if mode == "turbo":
            if req.backbone_repo: kw["backbone_repo"] = req.backbone_repo
            if req.decoder_repo:  kw["decoder_repo"] = req.decoder_repo
            if req.encoder_repo:  kw["encoder_repo"] = req.encoder_repo
            kw["device"] = req.backbone_device
            if req.hf_token: kw["hf_token"] = req.hf_token

        elif mode == "turbo_gpu":
            if req.backbone_repo: kw["backbone_repo"] = req.backbone_repo
            if req.decoder_repo:  kw["decoder_repo"] = req.decoder_repo
            kw["device"] = req.backbone_device
            kw["backend"] = req.backend
            if req.hf_token: kw["hf_token"] = req.hf_token

        elif mode == "standard":
            if req.backbone_repo: kw["backbone_repo"] = req.backbone_repo
            kw["backbone_device"] = req.backbone_device
            if req.codec_repo: kw["codec_repo"] = req.codec_repo
            kw["codec_device"] = req.codec_device
            if req.hf_token: kw["hf_token"] = req.hf_token

        elif mode in ("fast", "gpu"):
            if req.backbone_repo: kw["backbone_repo"] = req.backbone_repo
            kw["backbone_device"] = req.backbone_device
            if req.codec_repo: kw["codec_repo"] = req.codec_repo
            kw["codec_device"] = req.codec_device
            kw["memory_util"] = req.memory_util
            kw["tp"] = req.tp
            kw["enable_prefix_caching"] = req.enable_prefix_caching
            kw["enable_triton"] = req.enable_triton
            if req.hf_token: kw["hf_token"] = req.hf_token

        elif mode in ("remote", "api"):
            if req.backbone_repo: kw["api_base"] = req.backbone_repo

        elif mode == "xpu":
            if req.backbone_repo: kw["backbone_repo"] = req.backbone_repo

        logger.info("Initializing engine: mode=%s", mode)
        eng.tts = Vieneu(mode=mode, **kw)
        eng.current_mode = mode
        eng.current_backbone = req.backbone_repo or ""
        eng.current_codec = req.codec_repo or ""
        eng.model_loaded = True
        logger.info("Engine ready: mode=%s", mode)
        return {"status": "ok", "mode": mode}

    except Exception as e:
        eng.model_loaded = False
        logger.error("Init failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cleanup", summary="Cleanup GPU memory")
async def cleanup(_=Depends(verify_api_key)):
    if eng.tts is not None and hasattr(eng.tts, "cleanup_memory"):
        eng.tts.cleanup_memory()
    eng.cleanup_gpu()
    logger.info("Memory cleaned up")
    return {"status": "ok"}


@router.post("/shutdown", summary="Shutdown engine",
             description="Unload model and free all resources.")
async def shutdown(_=Depends(verify_api_key)):
    if eng.tts is not None:
        if hasattr(eng.tts, "close"):
            eng.tts.close()
        eng.tts = None
    eng.model_loaded = False
    eng.cleanup_gpu()
    logger.info("Engine shut down")
    return {"status": "ok"}
