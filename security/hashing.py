# ============================================================
# security/hashing.py  —  SHA-256 message integrity
# ============================================================

import hashlib
import hmac


def sha256(data: str) -> str:
    """Return the hex SHA-256 digest of *data*."""
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def hmac_sha256(data: str, key: str) -> str:
    """Return a keyed HMAC-SHA-256 hex digest — more secure for MACs."""
    return hmac.new(key.encode("utf-8"), data.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_integrity(data: str, expected_hash: str) -> bool:
    """Return True if SHA-256 of *data* matches *expected_hash*."""
    return hmac.compare_digest(sha256(data), expected_hash)
