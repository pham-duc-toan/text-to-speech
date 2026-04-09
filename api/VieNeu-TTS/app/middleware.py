"""Request logging and rate limiting middleware."""

import io
import time
from collections import defaultdict

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from .config import RATE_LIMIT_RPM, logger


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        ms = (time.time() - start) * 1000
        logger.info("%s %s %s %.0fms", request.method, request.url.path, response.status_code, ms)
        return response


_buckets: dict[str, list[float]] = defaultdict(list)


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if RATE_LIMIT_RPM <= 0:
            return await call_next(request)

        key = request.headers.get("X-API-Key") or (request.client.host if request.client else "unknown")
        now = time.time()
        _buckets[key] = [t for t in _buckets[key] if now - t < 60]

        if len(_buckets[key]) >= RATE_LIMIT_RPM:
            logger.warning("Rate limit hit: %s", key)
            return JSONResponse({"detail": "Rate limit exceeded. Try again later."}, status_code=429)

        _buckets[key].append(now)
        return await call_next(request)
