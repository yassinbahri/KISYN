import json
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.crypto import decrypt_credential, encrypt_credential
from app.models.tenant_credential import TenantCredential


def _store_credential(db: Session, tenant_id: uuid.UUID, payload: dict) -> TenantCredential:
    encrypted_blob, key_ref = encrypt_credential(json.dumps(payload).encode())

    existing = db.execute(
        select(TenantCredential).where(TenantCredential.tenant_id == tenant_id)
    ).scalar_one_or_none()
    if existing is not None:
        existing.encrypted_blob = encrypted_blob
        existing.key_ref = key_ref
        return existing

    credential = TenantCredential(
        tenant_id=tenant_id, encrypted_blob=encrypted_blob, key_ref=key_ref
    )
    db.add(credential)
    return credential


def load_credential(db: Session, tenant_id: uuid.UUID) -> dict | None:
    """IdP-agnostic load — the payload shape depends on Tenant.idp_type."""
    row = db.execute(
        select(TenantCredential).where(TenantCredential.tenant_id == tenant_id)
    ).scalar_one_or_none()
    if row is None:
        return None
    return json.loads(decrypt_credential(row.encrypted_blob, row.key_ref))


def store_google_credential(
    db: Session,
    tenant_id: uuid.UUID,
    service_account_key: dict,
    admin_email: str,
    customer_id: str = "my_customer",
) -> TenantCredential:
    return _store_credential(
        db,
        tenant_id,
        {
            "service_account_key": service_account_key,
            "admin_email": admin_email,
            "customer_id": customer_id,
        },
    )


def load_google_credential(db: Session, tenant_id: uuid.UUID) -> dict | None:
    return load_credential(db, tenant_id)


def store_entra_credential(
    db: Session,
    tenant_id: uuid.UUID,
    azure_tenant_id: str,
    client_id: str,
    client_secret: str,
) -> TenantCredential:
    return _store_credential(
        db,
        tenant_id,
        {
            "azure_tenant_id": azure_tenant_id,
            "client_id": client_id,
            "client_secret": client_secret,
        },
    )


def load_entra_credential(db: Session, tenant_id: uuid.UUID) -> dict | None:
    return load_credential(db, tenant_id)
