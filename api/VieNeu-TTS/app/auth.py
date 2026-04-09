"""API key authentication dependency."""

from typing import Optional
from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader
from .config import API_KEYS

_header = APIKeyHeader(name="X-API-Key", auto_error=False)


async def verify_api_key(api_key: Optional[str] = Security(_header)):
    """Validate API key. If no keys configured, allow open access."""
    if not API_KEYS:
        return
    if not api_key or api_key not in API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid or missing API key.")
