# Shadow-AI Discovery / KI-loven Compliance Tool — Build Spec

> Handoff spec for Claude Code. Build the **MVP scope** only. Respect the constraints; they are the product, not decoration. Prefer minimal, targeted, incremental changes over large scaffolds or rewrites.

---

## 1. What we're building

A privacy-preserving, **agentless** tool that discovers which AI tools an organisation's employees are actually using ("shadow AI") and produces a compliance-ready **AI inventory** for the EU AI Act (Norwegian: KI-loven).

It works by reading, read-only, which third-party AI apps employees have connected through the organisation's own identity provider (Google Workspace first), matching those against a curated **catalogue of known AI services**, classifying each by risk, and reporting the result **at organisation level only**.

It is not a firewall and not a monitoring tool. It answers "which AI is in use here, and what's the risk?" and produces the documentation the law expects.

---

## 2. Hard constraints (non-negotiable, design around these)

- **Agentless.** Nothing is installed on employee laptops or phones. All signal comes from the IdP admin APIs.
- **Read-only, narrowest scopes.** Never request write access. Request the minimum scope that works.
- **No content, ever.** Never read message contents, prompts, files, or emails. Only app identity, granted scopes, and counts.
- **Aggregate only in storage.** Persisted data is org-level: "N users use tool X." User identifiers may exist **transiently in memory during a scan** for de-duplication and counting, then MUST be dropped before persistence. No per-user rows in the stored inventory.
- **EEA only.** All processing and storage stays within the EEA. No dependency that ships data outside it.
- **Credentials are crown jewels.** IdP credentials/tokens are encrypted at rest with a per-tenant key, loaded via a secrets manager, never in plain env vars or committed.

---

## 3. MVP scope (build this)

1. **One collector: Google Workspace.** Read the OAuth tokens/apps employees have granted, per user, across the domain.
2. **Catalogue module** with a seed dataset (start ~30–50 known AI services) and a loader.
3. **Pipeline:** normalize → match against catalogue → classify risk → aggregate to org level → persist.
4. **Inventory API:** one authenticated endpoint returning the org's AI inventory.
5. **Minimal dashboard:** a single table view of discovered AI tools with risk level, user count, first/last seen, and an "unknown/unclassified" bucket.
6. **Security baseline:** encrypted credential storage, tenant isolation, audit log of the tool's own admin actions.

### Explicitly OUT of scope for v1 (do NOT build yet)
- Microsoft Entra collector (design the collector interface so it can be added later, but don't implement it).
- Network/DNS/proxy log collector.
- Hybrid "connected collector" or on-prem deployment.
- Billing, payments, multi-region, SSO for our own app.
- ML-based matching. Use deterministic matching (client IDs + domains) for now.

---

## 4. Architecture

Single **modular monolith** for v1 (one deployable backend), with clean internal module boundaries so pieces can split into services later. Do not build microservices now.

```
IdP (Google Workspace)
        │  read-only Admin SDK
        ▼
[collector] → [normalizer] → [matcher] ──▶ [classifier] → [aggregator] → Postgres (aggregate)
                                  │
                             [catalogue]
                                                                    │
                                                              [REST API] ──▶ [React dashboard]
```

Flow: collect raw grants → normalize to a common shape → match each against the catalogue → attach risk level → aggregate to org level (drop user IDs) → store → serve.

---

## 5. Tech stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, Alembic (migrations).
- **Google integration:** `google-api-python-client` + `google-auth` (Admin SDK Directory API; Reports API optional).
- **DB:** PostgreSQL.
- **Frontend:** React + TypeScript (Vite). Keep it minimal, one main view.
- **Packaging:** Docker + docker-compose for local dev (api + postgres + frontend).
- **Secrets/crypto:** a secrets-manager abstraction (env-backed locally, pluggable for cloud); per-tenant symmetric key for credential encryption (e.g. `cryptography` Fernet or envelope encryption).

---

## 6. Data model (core entities)

Keep it small. No per-user tables in the inventory.

| Entity | Key fields |
|---|---|
| `Tenant` | id, name, idp_type (`google` for now), created_at |
| `TenantCredential` | id, tenant_id, encrypted_blob, key_ref, created_at (encrypted IdP service-account creds) |
| `CatalogEntry` | id, name, vendor, category, domains[], oauth_client_ids[], risk_level (`low`/`medium`/`high`), data_residency, notes |
| `ScanRun` | id, tenant_id, started_at, finished_at, status, stats_json |
| `DiscoveredApp` | id, tenant_id, catalog_entry_id (nullable), app_identifier (clientId/displayText), display_name, user_count, first_seen, last_seen, risk_level (denormalized), status (`known`/`unknown`) |
| `AuditLog` | id, actor, action, target, timestamp (our own tool's admin actions) |

Notes:
- `DiscoveredApp` with `catalog_entry_id = null` and `status = unknown` is the "we found an app not in the catalogue" bucket. Surface these; they drive catalogue growth.
- `user_count` is the only user-derived figure stored. No user IDs, emails, or names persisted.

---

## 7. Google Workspace collector (v1 detail)

Auth: a **service account with domain-wide delegation**, impersonating an admin, OR admin OAuth consent. Read-only.

Suggested scopes (verify current names against Google docs before wiring):
- `https://www.googleapis.com/auth/admin.directory.user.readonly` — list domain users.
- `https://www.googleapis.com/auth/admin.directory.user.security` — read a user's issued OAuth tokens (Directory API `users.tokens`).
- `https://www.googleapis.com/auth/admin.reports.audit.readonly` — (optional) token authorize/revoke events via Reports API.

Steps:
1. List users in the domain (`directory.users.list`, paginated).
2. For each user, list granted third-party tokens (`directory.tokens.list`) → each has `clientId`, `displayText`, `scopes`.
3. Emit normalized records `{ app_identifier: clientId, display_name: displayText, scopes, user_ref }` where `user_ref` is used only in-memory for counting.
4. (Optional later) Use Reports API to get first/last authorization timestamps.

Design the collector behind an interface (e.g. `Collector.collect() -> Iterable[RawGrant]`) so an Entra collector can drop in later without touching the pipeline.

---

## 8. Catalogue

The catalogue is the product's moat. Treat it as a versioned dataset, not code.

- Seed file: `seed_catalog.json`, ~30–50 well-known AI services to start (ChatGPT/OpenAI, Claude/Anthropic, Gemini, Copilot, Perplexity, Jasper, common AI notetakers, etc.), each with `name, vendor, category, domains, oauth_client_ids, risk_level, data_residency, notes`.
- Loader upserts the seed into `CatalogEntry` on startup/migration.
- Matching is deterministic: match a discovered app to a catalogue entry by `oauth_client_ids` first, then by domain. No match → `status = unknown`.
- `risk_level` here is a pragmatic internal rating based on data exposure and approval risk (`low`/`medium`/`high`), plus a free-text `notes`. Do NOT hardcode formal AI Act tiers per app; the Act's tiers describe *uses*, not vendor apps. Keep the field simple and let `notes` capture AI Act relevance.

---

## 9. Privacy & security requirements (build in, not bolt on)

- Encrypt `TenantCredential` at rest with a per-tenant key; keys via the secrets abstraction, never committed.
- All DB access scoped by `tenant_id`; enforce tenant isolation at the query layer.
- Persist no user identifiers in the inventory. Add a test that asserts `DiscoveredApp` and related tables contain no email/user-id columns or values.
- Audit-log every read of IdP data and every admin action in `AuditLog`.
- TLS everywhere in deployment config. HTTPS-only.
- Provide a short `PRIVACY.md` stub documenting exactly what is and isn't collected (used later for sales/compliance).

---

## 10. Suggested repo structure

```
/backend
  /app
    /collectors
      base.py              # Collector interface
      google_workspace.py
    /catalog
      catalog.py           # loader + matching
      seed_catalog.json
    /pipeline
      normalize.py
      match.py
      classify.py
      aggregate.py
    /models                # SQLAlchemy models
    /api                   # FastAPI routers
    /core                  # config, db, crypto, secrets, audit
    main.py
  /migrations              # alembic
  pyproject.toml
/frontend                  # React + TS (Vite), one inventory view
/docker
  docker-compose.yml
README.md
PRIVACY.md
```

---

## 11. Build milestones (do them in order, small commits)

1. Backend skeleton: FastAPI app, config, Postgres connection, `Tenant` model, health endpoint, docker-compose. Nothing else.
2. Catalogue: model + `seed_catalog.json` + loader + deterministic matcher, with unit tests.
3. Google collector: read users + tokens for one test domain, return normalized raw grants. Config-driven; no persistence yet.
4. Pipeline: normalize → match → classify → aggregate to org level, dropping user refs; persist `DiscoveredApp` + `ScanRun`. Add the "no user identifiers persisted" test.
5. API: `POST /tenants/{id}/scan` (trigger) and `GET /tenants/{id}/inventory` (results), authenticated.
6. Dashboard: one table view (tool, risk, user_count, first/last seen) plus an "unknown" section.
7. Security pass: credential encryption, secrets abstraction, audit logging, tenant-scoped queries.

Stop at the end of each milestone and confirm before expanding. Don't implement anything from the out-of-scope list without an explicit go-ahead.

---

## 12. Coding conventions

- Minimal and targeted. Build only what the current milestone needs.
- Prefer surgical additions over refactors or rewrites of working code.
- Deterministic over clever: no ML, no premature abstraction beyond the collector interface.
- Every module boundary should be clean enough to later extract into its own service, but everything ships as one backend for v1.
- Write a test for each of the two things that matter most: catalogue matching, and the guarantee that no user identifiers are persisted.