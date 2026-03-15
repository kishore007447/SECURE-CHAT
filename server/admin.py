# ============================================================
# server/admin.py  —  Flask admin Blueprint
# ============================================================

import os
import sys
import time

from flask import Blueprint, request, jsonify, session

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import ADMIN_KEY
from database import connect
from encryption import decrypt
from logger import log_audit
from intrusion_detection import unauthorized_access

admin = Blueprint("admin", __name__)


def _require_admin():
    """Return None if authorised via session, else a JSON error response."""
    if not session.get("admin_logged_in"):
        ip = request.remote_addr
        unauthorized_access("admin_panel", resource="admin_endpoint", ip=ip)
        return jsonify({"error": "unauthorized"}), 403
    return None


@admin.route("/admin/login", methods=["POST"])
def admin_login():
    """Verify admin key and establish a secure session."""
    data = request.get_json(silent=True) or {}
    key = data.get("key", "")
    ip = request.remote_addr

    if key == ADMIN_KEY:
        session.permanent = True
        session["admin_logged_in"] = True
        log_audit("ADMIN_LOGIN_SUCCESS", user="admin", ip=ip)
        return jsonify({"status": "verified"})
    
    log_audit("ADMIN_LOGIN_FAIL", user="admin", ip=ip)
    unauthorized_access("admin_login", resource="login_attempt", ip=ip)
    return jsonify({"error": "invalid key"}), 401


@admin.route("/admin/logout", methods=["POST"])
def admin_logout():
    """Clear the admin session."""
    session.pop("admin_logged_in", None)
    log_audit("ADMIN_LOGOUT", user="admin")
    return jsonify({"status": "logged_out"})


@admin.route("/admin/auth_check", methods=["GET"])
def auth_check():
    """Simple endpoint to verify if the session is currently active."""
    err = _require_admin()
    if err:
        return err
    return jsonify({"status": "verified"})


# ── User management ───────────────────────────────────────────

@admin.route("/admin/users", methods=["GET"])
def list_users():
    err = _require_admin()
    if err:
        return err

    conn = connect()
    rows = conn.execute(
        "SELECT id, username, role, banned, created_at, last_login FROM users"
    ).fetchall()
    conn.close()

    user_list = [dict(r) for r in rows]
    log_audit("LIST_USERS", user="admin")
    return jsonify(user_list)


@admin.route("/admin/ban/<username>", methods=["POST"])
def ban_user(username: str):
    err = _require_admin()
    if err:
        return err

    conn = connect()
    conn.execute("UPDATE users SET banned=1 WHERE username=?", (username,))
    conn.commit()
    conn.close()

    log_audit(f"BAN user={username}", user="admin")
    return jsonify({"status": "banned", "user": username})


@admin.route("/admin/unban/<username>", methods=["POST"])
def unban_user(username: str):
    err = _require_admin()
    if err:
        return err

    conn = connect()
    conn.execute("UPDATE users SET banned=0 WHERE username=?", (username,))
    conn.commit()
    conn.close()

    log_audit(f"UNBAN user={username}", user="admin")
    return jsonify({"status": "unbanned", "user": username})


@admin.route("/admin/promote/<username>", methods=["POST"])
def promote_user(username: str):
    """Promote a user to the 'admin' role."""
    err = _require_admin()
    if err:
        return err

    conn = connect()
    conn.execute("UPDATE users SET role='admin' WHERE username=?", (username,))
    conn.commit()
    conn.close()

    log_audit(f"PROMOTE user={username}", user="admin")
    return jsonify({"status": "promoted", "user": username})


# ── Message management ────────────────────────────────────────

@admin.route("/admin/messages", methods=["GET"])
def list_messages():
    err = _require_admin()
    if err:
        return err

    conn = connect()
    rows = conn.execute(
        "SELECT id, sender, receiver, hash, timestamp, viewed FROM messages ORDER BY timestamp DESC LIMIT 200"
    ).fetchall()
    conn.close()

    log_audit("LIST_MESSAGES", user="admin")
    return jsonify([dict(r) for r in rows])


@admin.route("/admin/message/<int:msg_id>", methods=["GET"])
def get_message_detail(msg_id: int):
    """Fetch metadata and DECRYPTED content for a specific message (Admin auditing)."""
    err = _require_admin()
    if err:
        return err

    conn = connect()
    row = conn.execute(
        "SELECT id, sender, receiver, encrypted, hash, timestamp, viewed FROM messages WHERE id=?",
        (msg_id,)
    ).fetchone()
    conn.close()

    if not row:
        return jsonify({"error": "message not found"}), 404

    try:
        content = decrypted = decrypt(bytes(row["encrypted"]))
    except Exception:
        content = "[DECRYPTION_ERROR]"

    log_audit(f"INSPECT_MESSAGE id={msg_id}", user="admin")
    
    res = dict(row)
    del res["encrypted"]
    res["content"] = content
    return jsonify(res)


@admin.route("/admin/message/<int:msg_id>", methods=["DELETE"])
def delete_message(msg_id: int):
    """Force delete a message from the system."""
    err = _require_admin()
    if err:
        return err

    conn = connect()
    conn.execute("DELETE FROM messages WHERE id=?", (msg_id,))
    conn.commit()
    conn.close()

    log_audit(f"DELETE_MESSAGE id={msg_id}", user="admin")
    return jsonify({"status": "deleted", "id": msg_id})


@admin.route("/admin/security_events", methods=["GET"])
# ... (existing routes) ...
def security_events():
    err = _require_admin()
    if err:
        return err

    conn = connect()
    rows = conn.execute(
        "SELECT * FROM security_events ORDER BY timestamp DESC LIMIT 500"
    ).fetchall()
    conn.close()

    return jsonify([dict(r) for r in rows])
