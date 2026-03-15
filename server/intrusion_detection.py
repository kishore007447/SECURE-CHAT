# ============================================================
# server/intrusion_detection.py  —  Suspicious-event hooks
# ============================================================

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from logger import log_security, log_audit

# Thresholds — tune in production
_BRUTE_FORCE_THRESHOLD = 5   # failed logins before alert


def suspicious(event: str, user: str, ip: str = "unknown") -> None:
    """Log a suspicious event to the security log."""
    log_security(f"[ALERT] {event}", user=user, ip=ip)


def brute_force_detected(user: str, attempts: int, ip: str = "unknown") -> None:
    """Called when a user exceeds the failed-login threshold."""
    if attempts >= _BRUTE_FORCE_THRESHOLD:
        msg = f"BRUTE_FORCE — {attempts} failed attempts"
        log_security(msg, user=user, ip=ip)
        log_audit(msg, user=user)


def sql_injection_attempt(user: str, field: str, ip: str = "unknown") -> None:
    """Called when sanitizer detects a likely SQL injection payload."""
    msg = f"SQL_INJECTION_ATTEMPT — field={field}"
    log_security(msg, user=user, ip=ip)


def unauthorized_access(user: str, resource: str, ip: str = "unknown") -> None:
    """Called when a user tries to access a resource they're not allowed to."""
    msg = f"UNAUTHORIZED_ACCESS — resource={resource}"
    log_security(msg, user=user, ip=ip)
    log_audit(msg, user=user)
