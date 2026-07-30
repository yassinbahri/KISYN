import os

from app.core.api_keys import generate_api_key, hash_key
from app.core.crypto import decrypt_credential, encrypt_credential


def test_encrypt_decrypt_roundtrip(monkeypatch) -> None:
    monkeypatch.setenv("CREDENTIAL_MASTER_KEY", os.environ["CREDENTIAL_MASTER_KEY"])
    plaintext = b'{"service_account_key": "fake", "admin_email": "admin@example.com"}'
    encrypted_blob, wrapped_key = encrypt_credential(plaintext)
    assert encrypted_blob != plaintext
    assert decrypt_credential(encrypted_blob, wrapped_key) == plaintext


def test_each_credential_gets_a_distinct_data_key() -> None:
    blob_a, key_a = encrypt_credential(b"same-plaintext")
    blob_b, key_b = encrypt_credential(b"same-plaintext")
    assert key_a != key_b
    assert blob_a != blob_b


def test_api_key_hash_is_deterministic_and_key_not_recoverable() -> None:
    plaintext, prefix, hashed = generate_api_key()
    assert hash_key(plaintext) == hashed
    assert prefix == plaintext[:8]
    assert hashed not in plaintext
