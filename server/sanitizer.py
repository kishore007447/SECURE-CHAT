# ============================================================
# server/sanitizer.py  —  Input sanitisation helpers
# ============================================================

import html
import re
from typing import Any


# Characters that are dangerous in SQL even with parameterised queries
# (only used for extra logging; parameterised queries are the primary defence)
_SQL_PATTERN = re.compile(
    r"(\b(SELECT|INSERT|UPDATE|DELETE|DROP|UNION|ALTER|CREATE|EXEC|CAST|CHAR)\b|--|;)",
    re.IGNORECASE,
)

_MAX_LEN = {
    "username": 32,
    "message": 4096,
    "default": 256,
}


def sanitize(value: Any, field: str = "default") -> str:
    """
    • Strip leading/trailing whitespace
    • HTML-encode special characters (XSS prevention)
    • Enforce field-specific max length
    • Raise ValueError on null-byte injection attempts
    """
    if not isinstance(value, str):
        value = str(value)

    if "\x00" in value:
        raise ValueError("Null-byte injection detected")

    value = value.strip()
    value = html.escape(value, quote=True)

    limit = _MAX_LEN.get(field, _MAX_LEN["default"])
    if len(value) > limit:
        value = value[:limit]

    return value


def contains_sql_injection(value: str) -> bool:
    """Heuristic check — used for logging/alerting (not a replacement for params)."""
    return bool(_SQL_PATTERN.search(value))
