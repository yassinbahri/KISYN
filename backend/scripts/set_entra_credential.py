"""CLI: encrypt and store a tenant's Microsoft Entra ID app registration credential.

    python scripts/set_entra_credential.py <tenant-id> <azure-tenant-id> <client-id> <client-secret>

Also sets Tenant.idp_type to "entra" so the API dispatches to EntraCollector.
The client secret is envelope-encrypted before storage (app.core.crypto) and
never logged or printed back out.
"""

import sys
import uuid

from app.core.db import SessionLocal
from app.core.tenant_credentials import store_entra_credential
from app.models.tenant import Tenant


def main() -> None:
    if len(sys.argv) != 5:
        print(
            "usage: set_entra_credential.py <tenant-id> <azure-tenant-id> <client-id> <client-secret>",
            file=sys.stderr,
        )
        raise SystemExit(1)

    tenant_id = uuid.UUID(sys.argv[1])
    azure_tenant_id, client_id, client_secret = sys.argv[2], sys.argv[3], sys.argv[4]

    with SessionLocal() as db:
        tenant = db.get(Tenant, tenant_id)
        if tenant is None:
            print(f"no such tenant: {tenant_id}", file=sys.stderr)
            raise SystemExit(1)
        tenant.idp_type = "entra"
        store_entra_credential(db, tenant_id, azure_tenant_id, client_id, client_secret)
        db.commit()

    print(f"stored encrypted Entra ID credential for tenant {tenant_id}")


if __name__ == "__main__":
    main()
