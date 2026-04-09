"""VieNeu TTS API — entrypoint."""

from app import create_app
from app.config import HOST, PORT, API_KEYS, RATE_LIMIT_RPM, logger

app = create_app()

if __name__ == "__main__":
    import uvicorn

    logger.info("Starting VieNeu TTS API on %s:%d", HOST, PORT)
    if API_KEYS:
        logger.info("Auth enabled: %d API key(s) configured", len(API_KEYS))
    else:
        logger.warning("Auth DISABLED — no VIENEU_API_KEYS set. Open access.")
    logger.info("Rate limit: %d req/min per key", RATE_LIMIT_RPM)

    uvicorn.run(app, host=HOST, port=PORT)
