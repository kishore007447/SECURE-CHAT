# ============================================================
# security/password_policy.py  —  Password strength validator
# ============================================================

import re

# ≥12 chars, at least 1 lowercase, 1 uppercase, 1 digit, 1 special char
_PATTERN = re.compile(
    r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[@$!%*?&^#\-_=+<>]).{12,}$'
)


def strong(password: str) -> bool:
    """Return True iff *password* meets the minimum strength requirements."""
    return bool(_PATTERN.match(password))


def score(password: str) -> dict:
    """
    Return a detailed breakdown of which criteria *password* satisfies.
    Useful for building client-side strength meters.
    """
    return {
        "length_ok":    len(password) >= 12,
        "has_lower":    bool(re.search(r'[a-z]', password)),
        "has_upper":    bool(re.search(r'[A-Z]', password)),
        "has_digit":    bool(re.search(r'\d', password)),
        "has_special":  bool(re.search(r'[@$!%*?&^#\-_=+<>]', password)),
        "strong":       strong(password),
    }
