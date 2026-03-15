# ============================================================
# client/login_window.py  —  Tkinter Login UI
# ============================================================

import tkinter as tk
from tkinter import ttk, messagebox
import requests

SERVER = "http://localhost:5000"


class LoginWindow:
    def __init__(self, root: tk.Tk, on_success=None):
        self.root = root
        self.on_success = on_success
        root.title("Secure Chat — Login")
        root.resizable(False, False)
        root.configure(bg="#1a1a2e")

        self._build_ui()

    def _build_ui(self):
        frame = tk.Frame(self.root, bg="#1a1a2e", padx=40, pady=30)
        frame.pack()

        tk.Label(frame, text="🔐  Secure Chat", font=("Helvetica", 18, "bold"),
                 fg="#e94560", bg="#1a1a2e").pack(pady=(0, 20))

        tk.Label(frame, text="Username", fg="#a0a0b0", bg="#1a1a2e",
                 font=("Helvetica", 10)).pack(anchor="w")
        self.username_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.username_var, font=("Helvetica", 12),
                 bg="#16213e", fg="white", insertbackground="white",
                 relief="flat", width=28).pack(pady=(2, 12), ipady=6)

        tk.Label(frame, text="Password", fg="#a0a0b0", bg="#1a1a2e",
                 font=("Helvetica", 10)).pack(anchor="w")
        self.password_var = tk.StringVar()
        tk.Entry(frame, textvariable=self.password_var, show="•",
                 font=("Helvetica", 12), bg="#16213e", fg="white",
                 insertbackground="white", relief="flat", width=28).pack(pady=(2, 20), ipady=6)

        btn_frame = tk.Frame(frame, bg="#1a1a2e")
        btn_frame.pack()

        tk.Button(btn_frame, text="Login", command=self._login,
                  bg="#e94560", fg="white", font=("Helvetica", 11, "bold"),
                  relief="flat", padx=20, pady=8, cursor="hand2").pack(side="left", padx=5)

        tk.Button(btn_frame, text="Register", command=self._open_register,
                  bg="#0f3460", fg="white", font=("Helvetica", 11),
                  relief="flat", padx=20, pady=8, cursor="hand2").pack(side="left", padx=5)

        self.status = tk.Label(frame, text="", fg="#e94560", bg="#1a1a2e",
                               font=("Helvetica", 9))
        self.status.pack(pady=(10, 0))

    def _login(self):
        username = self.username_var.get().strip()
        password = self.password_var.get()
        if not username or not password:
            self.status.config(text="Please fill in all fields.")
            return

        self.status.config(text="Authenticating…")
        self.root.update()

        try:
            resp = requests.post(
                f"{SERVER}/login",
                json={"username": username, "password": password},
                timeout=8,
            )
            data = resp.json()
        except requests.RequestException as exc:
            self.status.config(text=f"Connection error: {exc}")
            return

        if resp.status_code == 200 and "token" in data:
            token = data["token"]
            if self.on_success:
                self.on_success(username, token)
        else:
            self.status.config(text=data.get("error", "Login failed"))

    def _open_register(self):
        from register_window import RegisterWindow
        top = tk.Toplevel(self.root)
        RegisterWindow(top)
