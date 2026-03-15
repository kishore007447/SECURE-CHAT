# ============================================================
# server/auth.py  —  bcrypt password hashing & verification
# ============================================================

import bcrypt


def hash_password(plaintext: str) -> bytes:
    """Return the bcrypt hash of *plaintext*."""
    return bcrypt.hashpw(plaintext.encode("utf-8"), bcrypt.gensalt(rounds=12))


def verify_password(plaintext: str, hashed: bytes) -> bool:
    """Return True if *plaintext* matches the stored *hashed* bytes."""
    return bcrypt.checkpw(plaintext.encode("utf-8"), hashed)
