# ============================================================
# server/database.py  —  SQLite initialisation & helpers
# ============================================================

import sqlite3
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import DATABASE


def connect() -> sqlite3.Connection:
    """Return a new DB connection with row factory."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")   # better concurrency
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init() -> None:
    """Create all tables if they do not already exist."""
    conn = connect()
    c = conn.cursor()

    # ── Users ────────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        username      TEXT    UNIQUE NOT NULL,
        password_hash BLOB    NOT NULL,
        role          TEXT    NOT NULL DEFAULT 'user',
        banned        INTEGER NOT NULL DEFAULT 0,
        created_at    REAL    NOT NULL DEFAULT (strftime('%s','now')),
        last_login    REAL,
        login_attempts INTEGER NOT NULL DEFAULT 0
    )
    """)

    # ── Messages ─────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        sender     TEXT    NOT NULL,
        receiver   TEXT    NOT NULL,
        encrypted  BLOB    NOT NULL,
        hash       TEXT    NOT NULL,
        timestamp  REAL    NOT NULL,
        viewed     INTEGER NOT NULL DEFAULT 0,
        view_time  REAL,
        ttl        REAL    NOT NULL DEFAULT 0   -- 0 = no self-destruct
    )
    """)

    # ── Security Events ───────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS security_events (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        event     TEXT    NOT NULL,
        username  TEXT,
        ip        TEXT,
        timestamp REAL    NOT NULL DEFAULT (strftime('%s','now'))
    )
    """)

    # ── Sessions ──────────────────────────────────────────────
    c.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        token     TEXT    PRIMARY KEY,
        username  TEXT    NOT NULL,
        created   REAL    NOT NULL,
        expires   REAL    NOT NULL,
        ip        TEXT
    )
    """)

    # ── Indexes ───────────────────────────────────────────────
    c.execute("CREATE INDEX IF NOT EXISTS idx_msg_receiver  ON messages(receiver)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_msg_sender    ON messages(sender)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_events_user   ON security_events(username)")

    conn.commit()
    conn.close()
    print("[DB] Initialised successfully.")


if __name__ == "__main__":
    init()
