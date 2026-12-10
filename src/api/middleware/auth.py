"""
src/api/middleware/auth.py
JWT Bearer token authentication middleware.
Supports two modes:
  - Full auth (production) : validates signed JWT
  - API key (simple)       : validates static key from env
"""

from __future__ import annotations
import os
import time
import hmac
import hashlib
import base64
import json
import logging
from typing import Optional
from fastapi import HTTPException, Security, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

logger = logging.getLogger(__name__)

def _jwt_secret() -> str:
    return os.getenv("JWT_SECRET", "change-me-in-production-min-32-chars!!")


def _api_key() -> str:
    return os.getenv("API_KEY", "")


def _auth_enabled() -> bool:
    return os.getenv("AUTH_ENABLED", "false").lower() == "true"


security = HTTPBearer(auto_error=False)


# ─── Minimal HS256 JWT (no external lib needed) ───────────────────────────────

def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    padding = 4 - len(s) % 4
    return base64.urlsafe_b64decode(s + "=" * padding)


def create_token(subject: str, expires_in: int = 86400) -> str:
    """Create a signed HS256 JWT valid for `expires_in` seconds."""
    header  = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64url_encode(json.dumps({
        "sub": subject,
        "iat": int(time.time()),
        "exp": int(time.time()) + expires_in,
    }).encode())
    signing_input = f"{header}.{payload}"
    sig = hmac.new(
        _jwt_secret().encode(),
        signing_input.encode(),
        hashlib.sha256,
    ).digest()
    return f"{signing_input}.{_b64url_encode(sig)}"


def verify_token(token: str) -> dict:
    """Verify JWT signature and expiry. Returns payload dict."""
    try:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid token format")
        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}"
        expected_sig = hmac.new(
            _jwt_secret().encode(),
            signing_input.encode(),
            hashlib.sha256,
        ).digest()
        provided_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, provided_sig):
            raise ValueError("Invalid signature")
        payload = json.loads(_b64url_decode(payload_b64))
        if payload.get("exp", 0) < time.time():
            raise ValueError("Token expired")
        return payload
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"Token validation failed: {e}") from e


# ─── FastAPI Dependencies ─────────────────────────────────────────────────────

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Security(security),
) -> Optional[dict]:
    """
    FastAPI dependency — validates JWT or API key.
    If AUTH_ENABLED=false (default), all requests pass through.
    """
    if not _auth_enabled():
        return {"sub": "anonymous", "auth": "disabled"}

    if credentials is None:
        # Try API key fallback
        raise HTTPException(
            status_code=401,
            detail="Authentication required. Provide Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials

    # Static API key check
    api_key = _api_key()
    if api_key and hmac.compare_digest(token, api_key):
        return {"sub": "api_key_user", "auth": "api_key"}

    # JWT check
    try:
        payload = verify_token(token)
        return payload
    except ValueError as e:
        raise HTTPException(
            status_code=401,
            detail=f"Invalid token: {e}",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Alias for routes that require auth
require_auth = Depends(get_current_user)
