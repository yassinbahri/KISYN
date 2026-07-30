"""CLI: grant (or update) a named user's role on a tenant, and set the
tenant's Entra directory id so SSO sign-ins map to it. This is how the first
Tenant Owner is seeded — an operator action, exactly like create_tenant.py —
after which that owner can manage the rest of their team.

    python scripts/assign_role.py <tenant-id> <email> <role> [--entra-tenant <tid>]

    role = viewer | assessor | compliance_approver | tenant_owner
"""

import argparse

from sqlalchemy import func, select

from app.core.db import SessionLocal
from app.models.tenant import Tenant
from app.models.tenant_user import TenantUser

ROLES = ("viewer", "assessor", "compliance_approver", "tenant_owner")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("tenant_id")
    parser.add_argument("email")
    parser.add_argument("role", choices=ROLES)
    parser.add_argument("--entra-tenant", dest="entra_tenant", default=None,
                        help="set the tenant's Entra directory (tid) so SSO maps to it")
    args = parser.parse_args()

    email = args.email.strip().lower()

    with SessionLocal() as db:
        tenant = db.get(Tenant, args.tenant_id)
        if tenant is None:
            raise SystemExit(f"no tenant {args.tenant_id}")

        if args.entra_tenant:
            tenant.entra_tenant_id = args.entra_tenant

        user = db.execute(
            select(TenantUser).where(
                TenantUser.tenant_id == tenant.id, func.lower(TenantUser.email) == email
            )
        ).scalar_one_or_none()
        if user is None:
            user = TenantUser(tenant_id=tenant.id, email=email, role=args.role)
            db.add(user)
            action = "created"
        else:
            user.role = args.role
            action = "updated"

        db.commit()
        print(f"{action} {email} as {args.role} on tenant {tenant.name}")
        if tenant.entra_tenant_id:
            print(f"tenant Entra directory: {tenant.entra_tenant_id}")


if __name__ == "__main__":
    main()
