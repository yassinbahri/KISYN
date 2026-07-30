# What Shadow-AI Discovery collects — and what it doesn't

This document describes the data this tool touches, in plain terms, for compliance review and customer due diligence.

## What we collect

- **App identity**: the OAuth client ID and display name of each third-party app your employees have granted access to, read from your identity provider's admin API (Google Workspace Admin SDK or Microsoft Entra ID / Graph).
- **Granted scopes**: which OAuth scopes each app was granted (e.g. "read email", "read profile") — used only to help classify risk, never to access the scope's underlying data ourselves.
- **Aggregate counts**: how many distinct employees granted each app access, and when that app was first/last observed in a scan — including an optional department/org-unit breakdown, which is never shown for a group smaller than the tenant's k-anonymity threshold (default 5; see `app/core/config.py`).
- **Use-case classification**: a compliance officer can tag *how* a discovered app is actually used (e.g. "HR recruitment", "general productivity"); this maps deterministically to an EU AI Act risk tier (`app/compliance/act_classifier.py`). This is metadata about the organisation's use of a tool, not about any individual employee.
- **Scope-sensitivity scoring**: a deterministic, keyword-based score (not ML) over the OAuth scopes an app was granted — e.g. flagging that an app can read email or export contacts (`app/compliance/scope_risk.py`).
- **Advisory-only AI suggestions**: an optional local, self-hosted model can (a) fuzzy-match an unfamiliar app's name against the catalogue, or (b) read a vendor's own *public* homepage to draft a suggested catalogue entry. Both only ever touch vendor/app-level public metadata — never customer or employee data — and neither ever changes an app's classification automatically; a human must review and approve. See "Local AI, not third-party AI" below.

## What we never collect

- **No message, file, or email content.** We never read the substance of anything employees produce with these AI tools.
- **No per-user records in storage.** Individual employee identifiers (emails, user IDs) are used only transiently, in memory, during a scan to de-duplicate and count distinct users. They are dropped before anything is written to the database — only the resulting count is persisted. See `app/pipeline/aggregate.py`. This holds on the failure path too: collectors call the provider once per user, so a mid-scan API error can carry that employee's address in its message, and the stored diagnostic is redacted before it is written (`app/pipeline/run.py::redact_scan_error`).
- **No write access.** The tool never modifies, revokes, or approves anything in your identity provider. All API scopes requested are read-only.
- **No data outside the EEA.** Processing and storage are kept within the EEA; no dependency in the MVP ships data outside it.

## How credentials are protected

Your identity provider credentials (e.g. a Google service-account key) are encrypted at rest using per-tenant envelope encryption (`app/core/crypto.py`): each tenant's credential is encrypted with its own randomly generated key, which is itself encrypted with a master key held by a secrets provider (`app/core/secrets.py`) — never in source control or plain environment variables in production.

## Access control and audit

- Every tenant's data is isolated by `tenant_id` at the database query layer; an API key only ever authorizes access to the one tenant it was issued for.
- Every read of identity-provider data, and every read of a tenant's compliance inventory through the API, is written to an internal audit log (`AuditLog`) recording who, what, and when.

## Local AI, not third-party AI

Where this tool uses AI at all (drafting a suggested catalogue entry for an unfamiliar app, `app/enrichment/`), it runs on a small model hosted on our own EEA infrastructure — never a third-party AI API. No prompt, vendor text, or organisational data is ever sent outside the EEA for this purpose. This is disabled by default (`ENRICHMENT_ENABLED=false`) and, when enabled, only ever fetches a vendor's public homepage — never anything from your identity provider or your employees.

## Lawful deployment, not just a technical scan

Norwegian law (Arbeidsmiljøloven §9-1/9-2) requires employers to inform, and for control measures consult, employee representatives before deploying a tool like this. `POST /tenants/{id}/scan` refuses to run (HTTP 428) until the tenant has recorded that this happened — see `ComplianceNotice` and `PUT /tenants/{id}/compliance-notice`. This is enforced by the API, not left to a policy document.

## Where this is enforced, not just documented

The claims above are backed by automated tests, not only this document:

- `backend/tests/test_pipeline.py::test_no_user_identifier_columns_on_discovered_app` and `test_scan_aggregates_and_drops_user_identifiers` assert no user identifier ever reaches the stored inventory.
- `backend/tests/test_pipeline.py::test_failed_scan_error_does_not_persist_employee_identifiers` asserts a collector error stored on a failed scan carries no employee address, while still keeping the status code an operator needs.
- `backend/tests/test_pipeline.py::test_org_unit_breakdown_suppresses_groups_below_k_anonymity_floor` asserts a department's count is never persisted (or left stale) below the anonymity threshold.
- `backend/tests/test_api.py::test_tenant_isolation_prevents_cross_tenant_data_access` asserts one tenant's API key cannot see another tenant's data.
- `backend/tests/test_api.py::test_scan_without_notice_returns_428` asserts scanning is blocked until the employee notice is on file.
- `backend/tests/test_pipeline.py::test_unknown_app_gets_advisory_fuzzy_match_suggestion` asserts a fuzzy-match suggestion never changes an app's known/unknown status.
- `backend/tests/test_api.py::test_enrich_then_review_flow` asserts approving an AI suggestion never changes the deterministic catalogue match.
