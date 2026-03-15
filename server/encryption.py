# ============================================================
# server/encryption.py  —  Server-side AES/Fernet encryption
# ============================================================
# The Fernet key is derived from the SECRET_KEY in config so it
# is stable across restarts (unlike generating a fresh key each
# time which would make stored ciphertext unreadable after a
# restart).
# ============================================================

import base64
import hashlib
import os
import sys

from cryptography.fernet import Fernet

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import SECRET_KEY


def _derive_key(secret: str) -> bytes:
    """Derive a 32-byte key from the secret and return as URL-safe base64."""
    raw = hashlib.sha256(secret.encode()).digest()   # 32 bytes
    return base64.urlsafe_b64encode(raw)             # Fernet requires 32-byte b64


_FERNET_KEY: bytes = _derive_key(SECRET_KEY)
_cipher: Fernet = Fernet(_FERNET_KEY)


def encrypt(msg: str) -> bytes:
    """Encrypt a plaintext string and return ciphertext bytes."""
    return _cipher.encrypt(msg.encode("utf-8"))


def decrypt(ciphertext: bytes) -> str:
    """Decrypt ciphertext bytes back to a plaintext string."""
    return _cipher.decrypt(ciphertext).decode("utf-8")


def rotate_key(new_secret: str) -> None:
    """
    Rotate the Fernet key.  Call this whenever SECRET_KEY is changed.
    Note: existing messages stored in the DB will need re-encryption.
    """
    global _FERNET_KEY, _cipher
    _FERNET_KEY = _derive_key(new_secret)
    _cipher = Fernet(_FERNET_KEY)
