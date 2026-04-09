# backend/encryption_utils.py
import os
from typing import Optional
from cryptography.fernet import Fernet, InvalidToken

try:
    # optional: load .env if python-dotenv is installed
    from dotenv import load_dotenv  # type: ignore
    load_dotenv()
except Exception:
    pass

_cipher: Optional[Fernet] = None
_ephemeral_key: Optional[bytes] = None

def _load_key() -> bytes:
    """
    Load the encryption key from environment.
    If ALLOW_EPHEMERAL_ENCRYPTION=true and ENCRYPTION_KEY is not set,
    generate a temporary key (dev only).
    """
    key = os.getenv("ENCRYPTION_KEY")
    if key:
        return key.encode()

    if os.getenv("ALLOW_EPHEMERAL_ENCRYPTION", "false").lower() in ("1", "true", "yes"):
        global _ephemeral_key
        if _ephemeral_key is None:
            _ephemeral_key = Fernet.generate_key()
            print(
                "[encryption_utils] WARNING: ENCRYPTION_KEY not set. "
                "Using EPHEMERAL in-memory key for THIS PROCESS ONLY. "
                "Set ENCRYPTION_KEY in your .env for stable encryption."
            )
        return _ephemeral_key

    raise RuntimeError(
        "ENCRYPTION_KEY is not set. Generate one with:\n"
        '  python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"\n'
        "then add to your env (e.g. .env):\n"
        "  ENCRYPTION_KEY=<the_key_here>\n"
    )

def _get_cipher() -> Fernet:
    global _cipher
    if _cipher is None:
        _cipher = Fernet(_load_key())
    return _cipher

def encrypt_output(text: str) -> str:
    if text is None:
        return ""
    token = _get_cipher().encrypt(text.encode("utf-8"))
    return token.decode("utf-8")

def decrypt_output(token: str) -> str:
    if not token:
        return ""
    try:
        plain = _get_cipher().decrypt(token.encode("utf-8"))
        return plain.decode("utf-8")
    except InvalidToken:
        print("[encryption_utils] ERROR: Invalid token or key mismatch.")
        raise