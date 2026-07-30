from cryptography.fernet import Fernet

from app.core.secrets import get_secret


def _master_key() -> bytes:
    return get_secret("CREDENTIAL_MASTER_KEY").encode()


def encrypt_credential(plaintext: bytes) -> tuple[bytes, bytes]:
    """Envelope-encrypts a tenant credential: a fresh per-tenant data key
    encrypts the payload, and the master key (from the secrets provider)
    encrypts that data key. Returns (encrypted_blob, wrapped_data_key)."""
    data_key = Fernet.generate_key()
    encrypted_blob = Fernet(data_key).encrypt(plaintext)
    wrapped_data_key = Fernet(_master_key()).encrypt(data_key)
    return encrypted_blob, wrapped_data_key


def decrypt_credential(encrypted_blob: bytes, wrapped_data_key: bytes) -> bytes:
    data_key = Fernet(_master_key()).decrypt(wrapped_data_key)
    return Fernet(data_key).decrypt(encrypted_blob)
