# ============================================================
# client/chat_window.py  —  Tkinter Chat UI
# ============================================================

import tkinter as tk
from tkinter import scrolledtext
import time
import threading
import requests

from websocket_client import WebSocketClient

SERVER = "http://localhost:5000"
WS_URI = "ws://localhost:6789"


class ChatWindow:
    def __init__(self, root: tk.Tk, username: str, token: str):
        self.root = root
        self.username = username
        self.token = token
        self.ws: WebSocketClient | None = None

        root.title(f"Secure Chat — {username}")
        root.configure(bg="#1a1a2e")
        root.geometry("700x520")
        root.minsize(600, 400)

        self._build_ui()
        self._connect_ws()
        self._poll_rest_messages()

    def _build_ui(self):
        # ── Header ────────────────────────────────────────────
        header = tk.Frame(self.root, bg="#16213e", pady=10)
        header.pack(fill="x")

        tk.Label(header, text="🔐  Secure Chat", font=("Helvetica", 14, "bold"),
                 fg="#e94560", bg="#16213e").pack(side="left", padx=15)

        tk.Label(header, text=f"Logged in as  {self.username}",
                 fg="#a0a0b0", bg="#16213e", font=("Helvetica", 10)).pack(side="right", padx=15)

        # ── Recipient bar ─────────────────────────────────────
        bar = tk.Frame(self.root, bg="#0f3460", pady=6)
        bar.pack(fill="x")

        tk.Label(bar, text="To:", fg="#a0a0b0", bg="#0f3460",
                 font=("Helvetica", 10)).pack(side="left", padx=(15, 5))
        self.recipient_var = tk.StringVar(value="")
        tk.Entry(bar, textvariable=self.recipient_var, font=("Helvetica", 10),
                 bg="#16213e", fg="white", insertbackground="white",
                 relief="flat", width=20).pack(side="left", ipady=4)

        self.ttl_var = tk.StringVar(value="30")
        tk.Label(bar, text="  Self-destruct (s):", fg="#a0a0b0", bg="#0f3460",
                 font=("Helvetica", 9)).pack(side="left", padx=(20, 5))
        tk.Entry(bar, textvariable=self.ttl_var, font=("Helvetica", 10),
                 bg="#16213e", fg="white", insertbackground="white",
                 relief="flat", width=6).pack(side="left", ipady=4)

        # ── Message area ──────────────────────────────────────
        self.chat_area = scrolledtext.ScrolledText(
            self.root, state="disabled", wrap="word",
            bg="#12122a", fg="#d0d0e0", font=("Helvetica", 11),
            relief="flat", padx=10, pady=10,
        )
        self.chat_area.pack(fill="both", expand=True, padx=0, pady=0)

        # Colour tags
        self.chat_area.tag_config("self",   foreground="#e94560")
        self.chat_area.tag_config("peer",   foreground="#4ec9b0")
        self.chat_area.tag_config("system", foreground="#888888", font=("Helvetica", 9, "italic"))

        # ── Input bar ─────────────────────────────────────────
        input_frame = tk.Frame(self.root, bg="#16213e", pady=8)
        input_frame.pack(fill="x", side="bottom")

        self.msg_var = tk.StringVar()
        self.msg_entry = tk.Entry(
            input_frame, textvariable=self.msg_var,
            font=("Helvetica", 12), bg="#0f3460", fg="white",
            insertbackground="white", relief="flat",
        )
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=(12, 6), ipady=8)
        self.msg_entry.bind("<Return>", lambda _: self._send())

        tk.Button(
            input_frame, text="Send ➤", command=self._send,
            bg="#e94560", fg="white", font=("Helvetica", 11, "bold"),
            relief="flat", padx=16, pady=8, cursor="hand2",
        ).pack(side="right", padx=(0, 12))

    # ── WebSocket ─────────────────────────────────────────────

    def _connect_ws(self):
        self.ws = WebSocketClient(
            uri=WS_URI,
            username=self.username,
            on_message=self._on_ws_message,
        )

    def _on_ws_message(self, payload: dict):
        if "error" in payload:
            self._append(f"[WS error] {payload['error']}", "system")
            return
        sender = payload.get("from", "?")
        body   = payload.get("body", "")
        ts     = time.strftime("%H:%M:%S", time.localtime(payload.get("ts", time.time())))
        self._append(f"[{ts}] {sender}: {body}", "peer")

    # ── REST polling (fallback / history) ─────────────────────

    def _poll_rest_messages(self):
        threading.Thread(target=self._fetch_and_display, daemon=True).start()
        self.root.after(10_000, self._poll_rest_messages)   # poll every 10 s

    def _fetch_and_display(self):
        try:
            resp = requests.get(
                f"{SERVER}/messages",
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=6,
            )
            if resp.status_code == 200:
                messages = resp.json()
                self.root.after(0, lambda: self._refresh_ui(messages))
        except Exception:
            pass

    def _refresh_ui(self, messages):
        """Clears and re-renders the chat window to sync with the server state."""
        # Preserve scroll position
        is_at_bottom = self.chat_area.yview()[1] == 1.0
        
        self.chat_area.configure(state="normal")
        self.chat_area.delete("1.0", "end")
        
        for msg in messages:
            tag = "self" if msg["sender"] == self.username else "peer"
            ts = time.strftime("%H:%M:%S", time.localtime(msg["timestamp"]))
            self.chat_area.insert("end", f"[{ts}] {msg['sender']}: {msg['message']}\n", tag)
            
        self.chat_area.configure(state="disabled")
        
        if is_at_bottom:
            self.chat_area.see("end")

    # ── Send ──────────────────────────────────────────────────

    def _send(self):
        body = self.msg_var.get().strip()
        if not body:
            return

        recipient = self.recipient_var.get().strip()
        try:
            ttl = float(self.ttl_var.get())
        except ValueError:
            ttl = 30.0

        self.msg_var.set("")
        # We don't _append locally here anymore; we wait for the server refresh
        # to ensure consistency and avoid duplication.

        # Send via REST (persisted, encrypted)
        threading.Thread(
            target=self._rest_send,
            args=(recipient, body, ttl),
            daemon=True,
        ).start()

        # Also broadcast via WebSocket for instant delivery
        if self.ws:
            self.ws.send(to=recipient, body=body)

    def _rest_send(self, receiver: str, body: str, ttl: float):
        try:
            requests.post(
                f"{SERVER}/send",
                json={"receiver": receiver, "message": body, "ttl": ttl},
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=8,
            )
            # Immediately trigger a local fetch to show the sent message
            self._fetch_and_display()
        except Exception:
            pass

    # ── Helpers ───────────────────────────────────────────────

    def _append(self, text: str, tag: str = ""):
        """Fallback for WebSocket instant messages."""
        self.chat_area.configure(state="normal")
        self.chat_area.insert("end", text + "\n", tag)
        self.chat_area.configure(state="disabled")
        self.chat_area.see("end")
