"""CLI: create a tenant and issue its first API key.

    python scripts/create_tenant.py "Acme Corp"

Prints the plaintext API key once; only its hash is stored, so it cannot be
recovered afterwards. There is no admin API for this deliberately - tenant
creation is an operator action, not a self-serve HTTP endpoint.
"""

import sys

from app.core.api_keys import generate_api_key
from app.core.db import SessionLocal
from app.models.api_key import ApiKey
from app.models.tenant import Tenant


def main() -> None:
    if len(sys.argv) != 2:
        print("usage: create_tenant.py <tenant-name>", file=sys.stderr)
        raise SystemExit(1)

    with SessionLocal() as db:
        tenant = Tenant(name=sys.argv[1])
        db.add(tenant)
        db.flush()

        plaintext, prefix, hashed = generate_api_key()
        db.add(ApiKey(tenant_id=tenant.id, key_prefix=prefix, hashed_key=hashed))
        db.commit()

        print(f"tenant_id: {tenant.id}")
        print(f"api_key:   {plaintext}   (shown once - store it securely)")


if __name__ == "__main__":
    main()
