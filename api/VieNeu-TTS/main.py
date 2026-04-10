"""VieNeu TTS API — entrypoint."""

from app import create_app
from app.config import HOST, PORT, API_KEYS, RATE_LIMIT_RPM, MODEL_MODE, logger
from app.engine import init_from_config

app = create_app()


@app.on_event("startup")
async def startup():
    logger.info("Loading model on startup (mode=%s)...", MODEL_MODE)
    try:
        init_from_config()
    except Exception as e:
        logger.error("Failed to load model on startup: %s", e)
        logger.warning("Server running but engine not loaded. Use POST /api/tts/init to load manually.")


if __name__ == "__main__":
    import uvicorn

    logger.info("Starting VieNeu TTS API on %s:%d", HOST, PORT)
    if API_KEYS:
        logger.info("Auth enabled: %d API key(s) configured", len(API_KEYS))
    else:
        logger.warning("Auth DISABLED — no VIENEU_API_KEYS set. Open access.")
    logger.info("Rate limit: %d req/min per key", RATE_LIMIT_RPM)

    uvicorn.run(app, host=HOST, port=PORT)
