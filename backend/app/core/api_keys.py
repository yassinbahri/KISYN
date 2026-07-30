import hashlib
import secrets


def generate_api_key() -> tuple[str, str, str]:
    """Returns (plaintext_key, prefix, hashed_key). Only the prefix and hash
    are ever persisted; the plaintext is shown to the operator once."""
    plaintext = secrets.token_urlsafe(32)
    prefix = plaintext[:8]
    return plaintext, prefix, hash_key(plaintext)


def hash_key(plaintext: str) -> str:
    return hashlib.sha256(plaintext.encode()).hexdigest()
