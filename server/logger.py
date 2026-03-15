# ============================================================
# server/logger.py  —  Security event & audit logging
# ============================================================

import os
import sys
import time
import threading
from typing import Optional

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import SECURITY_LOG, AUTH_LOG, AUDIT_LOG, LOG_DIR

_lock = threading.Lock()


def _ensure_log_dir() -> None:
    os.makedirs(LOG_DIR, exist_ok=True)


def _write(filepath: str, line: str) -> None:
    _ensure_log_dir()
    with _lock:
        with open(filepath, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def log_security(event: str, user: Optional[str] = None, ip: Optional[str] = None) -> None:
    """Write to security.log."""
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    parts = [ts, event]
    if user:
        parts.append(f"user={user}")
    if ip:
        parts.append(f"ip={ip}")
    _write(SECURITY_LOG, " | ".join(parts))


def log_auth(event: str, user: Optional[str] = None, ip: Optional[str] = None) -> None:
    """Write to auth.log."""
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    parts = [ts, event]
    if user:
        parts.append(f"user={user}")
    if ip:
        parts.append(f"ip={ip}")
    _write(AUTH_LOG, " | ".join(parts))


def log_audit(event: str, user: Optional[str] = None, ip: Optional[str] = None) -> None:
    """Write to audit.log — immutable record of privileged actions."""
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())
    parts = [ts, "AUDIT", event]
    if user:
        parts.append(f"user={user}")
    if ip:
        parts.append(f"ip={ip}")
    _write(AUDIT_LOG, " | ".join(parts))


# Backwards-compat shim used by intrusion_detection.py
def log(event: str) -> None:
    log_security(event)
