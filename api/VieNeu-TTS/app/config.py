"""Centralized configuration from environment variables."""

import os
import logging

# Auth
_raw_keys = os.getenv("VIENEU_API_KEYS", "")
API_KEYS: set[str] = {k.strip() for k in _raw_keys.split(",") if k.strip()} if _raw_keys else set()

# Rate limiting
RATE_LIMIT_RPM: int = int(os.getenv("VIENEU_RATE_LIMIT_RPM", "60"))

# Server
HOST: str = os.getenv("VIENEU_HOST", "0.0.0.0")
PORT: int = int(os.getenv("VIENEU_PORT", "5000"))

# Logging
LOG_LEVEL: str = os.getenv("VIENEU_LOG_LEVEL", "INFO").upper()

logging.basicConfig(
    level=LOG_LEVEL,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger("VieNeu.API")
