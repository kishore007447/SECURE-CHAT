# ============================================================
# client/client_app.py  —  Application entry point
# ============================================================

import sys
import os
import tkinter as tk

# Allow importing login/register/chat from same directory
sys.path.insert(0, os.path.dirname(__file__))

from login_window import LoginWindow
from chat_window  import ChatWindow


def main():
    root = tk.Tk()
    root.resizable(False, False)

    chat_root: tk.Toplevel | None = None

    def on_login_success(username: str, token: str):
        nonlocal chat_root
        # Hide the login window instead of destroying it
        root.withdraw()
        chat_root = tk.Toplevel()
        chat_root.protocol("WM_DELETE_WINDOW", on_close)
        ChatWindow(chat_root, username=username, token=token)

    def on_close():
        if chat_root:
            chat_root.destroy()
        root.destroy()
        sys.exit(0)

    LoginWindow(root, on_success=on_login_success)
    root.mainloop()


if __name__ == "__main__":
    main()
