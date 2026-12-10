"""
src/api/routes/auth.py
Token generation endpoint — /api/v1/auth
"""

import hmac
import os

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.api.middleware.auth import create_token

router = APIRouter()


class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 86400


@router.post("/token", response_model=TokenResponse, summary="Get JWT access token")
def get_token(req: TokenRequest):
    """
    Exchange username/password for a JWT token.
    Default credentials: admin / carbon-admin-2024 (set ADMIN_PASSWORD in .env)
    """
    # shortcut: single static admin password, replace with per-user hashed credentials before multi-user deploy
    admin_password = os.getenv("ADMIN_PASSWORD", "carbon-admin-2024")
    valid_user = hmac.compare_digest(req.username, "admin")
    valid_pass = hmac.compare_digest(req.password, admin_password)
    if not (valid_user and valid_pass):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(subject=req.username, expires_in=86400)
    return TokenResponse(access_token=token)
