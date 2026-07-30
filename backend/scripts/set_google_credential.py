"""CLI: encrypt and store a tenant's Google Workspace service-account credential.

    python scripts/set_google_credential.py <tenant-id> <service-account.json> <admin-email> [customer-id]

The service-account JSON and admin email are envelope-encrypted before
storage (app.core.crypto) and never logged or printed back out.
"""

import json
import sys
import uuid

from app.core.db import SessionLocal
from app.core.tenant_credentials import store_google_credential


def main() -> None:
    if len(sys.argv) not in (4, 5):
        print(
            "usage: set_google_credential.py <tenant-id> <service-account.json> "
            "<admin-email> [customer-id]",
            file=sys.stderr,
        )
        raise SystemExit(1)

    tenant_id = uuid.UUID(sys.argv[1])
    with open(sys.argv[2], encoding="utf-8") as f:
        service_account_key = json.load(f)
    admin_email = sys.argv[3]
    customer_id = sys.argv[4] if len(sys.argv) == 5 else "my_customer"

    with SessionLocal() as db:
        store_google_credential(db, tenant_id, service_account_key, admin_email, customer_id)
        db.commit()

    print(f"stored encrypted Google Workspace credential for tenant {tenant_id}")


if __name__ == "__main__":
    main()
