# ============================================================
# client/encryption_client.py  —  Client-side Fernet encryption
# ============================================================
# Keys should be exchanged out-of-band (e.g. via X3DH) in a
# real production system.  For now, uses a per-session key.
# ============================================================

from cryptography.fernet import Fernet


class ClientCipher:
    """
    Manages a Fernet cipher for a single chat session.
    Both parties must share the same key (established via
    a secure key-exchange step before chatting).
    """

    def __init__(self, key: bytes | None = None) -> None:
        self.key = key or Fernet.generate_key()
        self._cipher = Fernet(self.key)

    def encrypt(self, plaintext: str) -> bytes:
        return self._cipher.encrypt(plaintext.encode("utf-8"))

    def decrypt(self, ciphertext: bytes) -> str:
        return self._cipher.decrypt(ciphertext).decode("utf-8")

    def key_b64(self) -> str:
        """Return the raw Fernet key as a URL-safe base64 string for sharing."""
        return self.key.decode("utf-8")

    @classmethod
    def from_b64(cls, b64_key: str) -> "ClientCipher":
        return cls(key=b64_key.encode("utf-8"))
