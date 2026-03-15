# ============================================================
# security/key_exchange.py  —  X25519 identity key (placeholder)
# ============================================================
# This forms the foundation for a future Signal-style X3DH key
# agreement + Double Ratchet implementation.
# ============================================================

from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    PrivateFormat,
    NoEncryption,
)


class IdentityKey:
    """
    An X25519 identity key pair.
    In production, the private key must be stored in secure
    hardware (TPM / Secure Enclave) or at minimum an encrypted
    key store — never in plaintext on disk.
    """

    def __init__(self) -> None:
        self.private = x25519.X25519PrivateKey.generate()
        self.public  = self.private.public_key()

    def public_bytes(self) -> bytes:
        return self.public.public_bytes(Encoding.Raw, PublicFormat.Raw)

    def private_bytes(self) -> bytes:
        return self.private.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())

    def exchange(self, peer_public_bytes: bytes) -> bytes:
        """Perform ECDH with the peer's raw X25519 public key bytes.
        Returns a 32-byte shared secret — derive a session key from this
        using HKDF before using it for encryption.
        """
        peer_key = x25519.X25519PublicKey.from_public_bytes(peer_public_bytes)
        return self.private.exchange(peer_key)
