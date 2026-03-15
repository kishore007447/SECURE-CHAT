# ============================================================
# config.py  —  Central configuration for Secure Chat Platform
# ============================================================

import os

# ── Server ────────────────────────────────────────────────────
HOST            = os.environ.get("CHAT_HOST",   "0.0.0.0")
PORT            = int(os.environ.get("CHAT_PORT", 5000))
WS_PORT         = int(os.environ.get("WS_PORT",   6789))
DEBUG           = os.environ.get("CHAT_DEBUG", "false").lower() == "true"

# ── Security ──────────────────────────────────────────────────
SECRET_KEY      = os.environ.get("SECRET_KEY",  "CHANGE_THIS_SECRET_IN_PRODUCTION")
ADMIN_KEY       = os.environ.get("ADMIN_KEY",   "ULTRA_SECRET_ADMIN_CHANGE_ME")
TOKEN_SECRET    = os.environ.get("TOKEN_SECRET", "TOKEN_SECRET_CHANGE_IN_PRODUCTION")
TOKEN_TTL       = 3600          # seconds before JWT expires

# ── Database ──────────────────────────────────────────────────
DATABASE        = os.environ.get("CHAT_DB", "chat.db")

# ── Rate Limiting ─────────────────────────────────────────────
RATE_LIMIT      = 30            # max requests per window
RATE_WINDOW     = 60            # window size in seconds

# ── Logging ───────────────────────────────────────────────────
LOG_DIR         = "logs"
SECURITY_LOG    = f"{LOG_DIR}/security.log"
AUTH_LOG        = f"{LOG_DIR}/auth.log"
AUDIT_LOG       = f"{LOG_DIR}/audit.log"

# ── Message Self-Destruct ─────────────────────────────────────
DEFAULT_VIEW_TTL = 30           # seconds after first view before message is removed
