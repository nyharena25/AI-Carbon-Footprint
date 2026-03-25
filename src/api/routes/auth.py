"""
src/api/routes/auth.py
Token generation endpoint — /api/v1/auth
"""

import os
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.api.middleware.auth import create_token

router = APIRouter()

ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "carbon-admin-2024")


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
    if req.username != "admin" or req.password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    token = create_token(subject=req.username, expires_in=86400)
    return TokenResponse(access_token=token)
