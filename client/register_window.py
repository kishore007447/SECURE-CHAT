# ============================================================
# client/register_window.py  —  Tkinter Registration UI
# ============================================================

import tkinter as tk
from tkinter import messagebox
import sys
import os
import requests

SERVER = "http://localhost:5000"

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from security.password_policy import score as pw_score


class RegisterWindow:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("Secure Chat — Register")
        root.resizable(False, False)
        root.configure(bg="#1a1a2e")
        self._build_ui()

    def _build_ui(self):
        frame = tk.Frame(self.root, bg="#1a1a2e", padx=40, pady=30)
        frame.pack()

        tk.Label(frame, text="Create Account", font=("Helvetica", 16, "bold"),
                 fg="#e94560", bg="#1a1a2e").pack(pady=(0, 20))

        tk.Label(frame, text="Username", fg="#a0a0b0", bg="#1a1a2e",
                 font=("Helvetica", 10)).pack(anchor="w")
        self.username_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.username_var, font=("Helvetica", 12),
                 bg="#16213e", fg="white", insertbackground="white",
                 relief="flat", width=28).pack(pady=(2, 12), ipady=6)

        tk.Label(frame, text="Password  (≥12 chars, upper, lower, digit, special)",
                 fg="#a0a0b0", bg="#1a1a2e", font=("Helvetica", 9)).pack(anchor="w")
        self.password_var = tk.StringVar()
        self.password_var.trace_add("write", self._update_strength)
        tk.Entry(frame, textvariable=self.password_var, show="•",
                 font=("Helvetica", 12), bg="#16213e", fg="white",
                 insertbackground="white", relief="flat", width=28).pack(pady=(2, 4), ipady=6)

        # Strength meter
        self.strength_label = tk.Label(frame, text="", fg="#888", bg="#1a1a2e",
                                       font=("Helvetica", 9))
        self.strength_label.pack(anchor="w", pady=(0, 12))

        tk.Label(frame, text="Confirm Password", fg="#a0a0b0", bg="#1a1a2e",
                 font=("Helvetica", 10)).pack(anchor="w")
        self.confirm_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.confirm_var, show="•",
                 font=("Helvetica", 12), bg="#16213e", fg="white",
                 insertbackground="white", relief="flat", width=28).pack(pady=(2, 20), ipady=6)

        tk.Button(frame, text="Create Account", command=self._register,
                  bg="#e94560", fg="white", font=("Helvetica", 11, "bold"),
                  relief="flat", padx=20, pady=8, cursor="hand2").pack()

        self.status = tk.Label(frame, text="", fg="#e94560", bg="#1a1a2e",
                               font=("Helvetica", 9))
        self.status.pack(pady=(10, 0))

    def _update_strength(self, *_):
        pw = self.password_var.get()
        s = pw_score(pw)
        met = sum([s["length_ok"], s["has_lower"], s["has_upper"], s["has_digit"], s["has_special"]])
        bars = "▓" * met + "░" * (5 - met)
        colours = ["#e94560", "#e94560", "#f5a623", "#f5a623", "#2ecc71", "#2ecc71"]
        self.strength_label.config(text=f"Strength: {bars}", fg=colours[met])

    def _register(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        confirm  = self.confirm_var.get()

        if not username or not password:
            self.status.config(text="All fields required.")
            return

        if password != confirm:
            self.status.config(text="Passwords do not match.")
            return

        self.status.config(text="Creating account…")
        self.root.update()

        try:
            resp = requests.post(
                f"{SERVER}/register",
                json={"username": username, "password": password},
                timeout=8,
            )
            data = resp.json()
        except requests.RequestException as exc:
            self.status.config(text=f"Connection error: {exc}")
            return

        if resp.status_code == 201:
            messagebox.showinfo("Success", "Account created! Please log in.")
            self.root.destroy()
        else:
            self.status.config(text=data.get("error", "Registration failed"))
