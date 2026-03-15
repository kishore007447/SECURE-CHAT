# ============================================================
# security/token_manager.py  —  JWT creation & verification
# ============================================================

import os
import sys
import time

import jwt

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import TOKEN_SECRET, TOKEN_TTL


def create(username: str) -> str:
    """Return a signed JWT for *username* that expires after TOKEN_TTL seconds."""
    payload = {
        "user": username,
        "iat":  int(time.time()),
        "exp":  int(time.time()) + TOKEN_TTL,
    }
    return jwt.encode(payload, TOKEN_SECRET, algorithm="HS256")


def verify(token: str) -> str | None:
    """
    Decode and verify *token*.
    Return the username on success, None on any failure.
    """
    if not token:
        return None
    try:
        data = jwt.decode(token, TOKEN_SECRET, algorithms=["HS256"])
        return data.get("user")
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


def remaining_ttl(token: str) -> int:
    """Return seconds until token expires, or 0 if expired/invalid."""
    try:
        data = jwt.decode(token, TOKEN_SECRET, algorithms=["HS256"])
        return max(0, int(data["exp"] - time.time()))
    except Exception:
        return 0
