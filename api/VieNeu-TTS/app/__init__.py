"""VieNeu TTS API — FastAPI application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .middleware import RequestLoggingMiddleware, RateLimitMiddleware
from .routers import all_routers


def create_app() -> FastAPI:
    app = FastAPI(
        title="VieNeu TTS API",
        version="1.0.0",
        description="Vietnamese Text-to-Speech API — auth, rate limiting, full model features.",
    )

    # Middleware (order matters: last added = first executed)
    app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RateLimitMiddleware)

    # Routers
    for router in all_routers:
        app.include_router(router)

    return app
