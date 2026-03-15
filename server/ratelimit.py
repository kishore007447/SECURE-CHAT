# ============================================================
# server/ratelimit.py  —  Sliding-window rate limiter
# ============================================================

import time
import threading
from typing import Dict, List

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import RATE_LIMIT, RATE_WINDOW

_lock = threading.Lock()
_requests: Dict[str, List[float]] = {}


def allow(user: str) -> bool:
    """
    Return True if *user* is within their rate limit.
    Uses a sliding window of RATE_WINDOW seconds, allowing
    at most RATE_LIMIT requests per window.
    Automatically evicts stale entries to save memory.
    """
    now = time.time()

    with _lock:
        bucket = _requests.get(user, [])
        # Remove timestamps outside the current window
        bucket = [t for t in bucket if now - t < RATE_WINDOW]

        if len(bucket) >= RATE_LIMIT:
            return False

        bucket.append(now)
        _requests[user] = bucket
        return True


def reset(user: str) -> None:
    """Reset the rate-limit counter for *user* (e.g. after a ban)."""
    with _lock:
        _requests.pop(user, None)


def request_count(user: str) -> int:
    """Return the number of requests *user* has made in the current window."""
    now = time.time()
    with _lock:
        bucket = _requests.get(user, [])
        return len([t for t in bucket if now - t < RATE_WINDOW])
