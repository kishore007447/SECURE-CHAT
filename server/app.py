# ============================================================
# server/app.py  —  Main Flask API
# ============================================================

import os
import sys
import time
import threading

from flask import Flask, request, jsonify
from flask_cors import CORS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import database
from encryption import encrypt, decrypt
from security.hashing import sha256
from security.token_manager import create as create_token, verify as verify_token
from security.password_policy import strong as is_strong_password
from auth import hash_password, verify_password
from ratelimit import allow as rate_allow
from sanitizer import sanitize, contains_sql_injection
from logger import log_security, log_auth, log_audit
from intrusion_detection import (
    suspicious,
    brute_force_detected,
    sql_injection_attempt,
    unauthorized_access,
)
from admin import admin
from config import (
    SECRET_KEY, HOST, PORT, DEBUG, DEFAULT_VIEW_TTL
)

# ── App setup ─────────────────────────────────────────────────
app = Flask(__name__)
app.secret_key = SECRET_KEY
CORS(app, resources={r"/*": {"origins": "*"}})

app.register_blueprint(admin)


# ── Self-destruct background worker ───────────────────────────

def _self_destruct_worker():
    """
    Every 10 s: delete any messages whose TTL has expired
    (i.e., viewed + ttl seconds have passed).
    """
    while True:
        time.sleep(10)
        try:
            now = time.time()
            conn = database.connect()
            conn.execute(
                """DELETE FROM messages
                   WHERE viewed=1
                     AND ttl > 0
                     AND view_time IS NOT NULL
                     AND (view_time + ttl) < ?""",
                (now,),
            )
            conn.commit()
            conn.close()
        except Exception as exc:
            log_security(f"self_destruct_worker error: {exc}")


threading.Thread(target=_self_destruct_worker, daemon=True).start()


# ── Helpers ───────────────────────────────────────────────────

def _get_user_from_token() -> str | None:
    token = request.headers.get("Authorization", "")
    if token.startswith("Bearer "):
        token = token[7:]
    return verify_token(token)


def _check_banned(username: str) -> bool:
    conn = database.connect()
    row = conn.execute(
        "SELECT banned FROM users WHERE username=?", (username,)
    ).fetchone()
    conn.close()
    return bool(row and row["banned"])


# ── Routes ────────────────────────────────────────────────────

@app.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    ip = request.remote_addr

    try:
        username = sanitize(data.get("username", ""), "username")
        password = data.get("password", "")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if contains_sql_injection(username):
        sql_injection_attempt("anonymous", field="username", ip=ip)
        return jsonify({"error": "invalid input"}), 400

    if not username or not password:
        return jsonify({"error": "username and password required"}), 400

    if not is_strong_password(password):
        return jsonify({
            "error": "Password must be ≥12 chars and contain uppercase, lowercase, digit, and special character"
        }), 400

    pw_hash = hash_password(password)
    conn = database.connect()
    try:
        conn.execute(
            "INSERT INTO users(username, password_hash) VALUES(?, ?)",
            (username, pw_hash),
        )
        conn.commit()
    except Exception:
        conn.close()
        return jsonify({"error": "username already taken"}), 409
    conn.close()

    log_auth(f"REGISTER success", user=username, ip=ip)
    return jsonify({"status": "registered"}), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    ip = request.remote_addr

    username = data.get("username", "")
    password = data.get("password", "")

    if not username or not password:
        return jsonify({"error": "credentials required"}), 400

    if not rate_allow(f"login:{ip}"):
        log_security("RATE_LIMIT login", ip=ip)
        return jsonify({"error": "too many requests"}), 429

    conn = database.connect()
    row = conn.execute(
        "SELECT password_hash, banned, login_attempts FROM users WHERE username=?",
        (username,),
    ).fetchone()

    if not row:
        conn.close()
        log_auth("LOGIN_FAIL unknown_user", user=username, ip=ip)
        return jsonify({"error": "invalid credentials"}), 401

    if row["banned"]:
        conn.close()
        log_auth("LOGIN_FAIL banned", user=username, ip=ip)
        return jsonify({"error": "account banned"}), 403

    # Verify password
    if not verify_password(password, row["password_hash"]):
        attempts = row["login_attempts"] + 1
        conn.execute(
            "UPDATE users SET login_attempts=? WHERE username=?",
            (attempts, username),
        )
        conn.commit()
        conn.close()
        brute_force_detected(username, attempts, ip=ip)
        log_auth(f"LOGIN_FAIL attempts={attempts}", user=username, ip=ip)
        return jsonify({"error": "invalid credentials"}), 401

    # Reset attempts on success
    conn.execute(
        "UPDATE users SET login_attempts=0, last_login=? WHERE username=?",
        (time.time(), username),
    )
    conn.commit()
    conn.close()

    token = create_token(username)
    log_auth("LOGIN_SUCCESS", user=username, ip=ip)
    return jsonify({"token": token, "username": username})


@app.route("/send", methods=["POST"])
def send():
    user = _get_user_from_token()
    ip = request.remote_addr

    if not user:
        return jsonify({"error": "unauthorized"}), 401

    if _check_banned(user):
        return jsonify({"error": "account banned"}), 403

    if not rate_allow(user):
        log_security("RATE_LIMIT send", user=user, ip=ip)
        return jsonify({"error": "rate limit exceeded"}), 429

    data = request.get_json(silent=True) or {}
    try:
        receiver = sanitize(data.get("receiver", ""), "username")
        message = sanitize(data.get("message", ""), "message")
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if contains_sql_injection(message):
        sql_injection_attempt(user, field="message", ip=ip)
        return jsonify({"error": "invalid input"}), 400

    if not receiver or not message:
        return jsonify({"error": "receiver and message required"}), 400

    ttl = float(data.get("ttl", DEFAULT_VIEW_TTL))   # self-destruct seconds

    enc = encrypt(message)
    h = sha256(message)

    conn = database.connect()
    conn.execute(
        """INSERT INTO messages(sender, receiver, encrypted, hash, timestamp, ttl)
           VALUES(?, ?, ?, ?, ?, ?)""",
        (user, receiver, enc, h, time.time(), ttl),
    )
    conn.commit()
    conn.close()

    return jsonify({"status": "sent"})


@app.route("/messages", methods=["GET"])
def get_messages():
    user = _get_user_from_token()
    if not user:
        return jsonify({"error": "unauthorized"}), 401

    if _check_banned(user):
        return jsonify({"error": "account banned"}), 403

    conn = database.connect()
    rows = conn.execute(
        """SELECT id, sender, receiver, encrypted, hash, timestamp, viewed, ttl
           FROM messages
           WHERE (receiver=? OR sender=?)
             AND (viewed=0 OR ttl=0 OR (view_time + ttl) > ?)
           ORDER BY timestamp""",
        (user, user, time.time()),
    ).fetchall()

    result = []
    for r in rows:
        try:
            plaintext = decrypt(bytes(r["encrypted"]))
        except Exception:
            plaintext = "[decryption error]"

        # Mark as viewed if not already
        if not r["viewed"]:
            conn.execute(
                "UPDATE messages SET viewed=1, view_time=? WHERE id=?",
                (time.time(), r["id"]),
            )

        result.append({
            "id":        r["id"],
            "sender":    r["sender"],
            "receiver":  r["receiver"],
            "message":   plaintext,
            "hash":      r["hash"],
            "timestamp": r["timestamp"],
            "viewed":    bool(r["viewed"]),
            "ttl":       r["ttl"],
        })

    conn.commit()
    conn.close()
    return jsonify(result)


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "ts": time.time()})


@app.route("/admin", methods=["GET"])
def admin_page():
    """Serves the web admin dashboard."""
    return app.send_static_file("admin.html")


# ── Entry point ───────────────────────────────────────────────

if __name__ == "__main__":
    database.init()
    app.run(host=HOST, port=PORT, debug=DEBUG)
