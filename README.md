# Shadow-AI Discovery

Privacy-preserving, agentless discovery of shadow AI usage for EU AI Act (KI-loven) compliance reporting. See [Project.md](docs/Project.md) for the full build spec.

## Status

MVP scope (Milestones 1-7) implemented: backend skeleton, catalogue, Google Workspace collector, discovery pipeline, authenticated API, dashboard, and a security pass (encrypted credentials, audit logging, tenant isolation). See [PRIVACY.md](docs/PRIVACY.md) for what is and isn't collected.

Beyond the MVP: a Microsoft Entra ID collector (multi-IdP), department/org-unit breakdown with a k-anonymity floor, a use-case questionnaire mapping discovered apps to EU AI Act risk tiers, and an employee notice/consultation record that gates scanning per Arbeidsmiljøloven §9-1/9-2.

Also: a deterministic scope-sensitivity score, advisory-only fuzzy catalogue matching for unfamiliar app names, and an optional local-LLM "unknown app dossier" that drafts a suggested catalogue entry from a vendor's public homepage — self-hosted, EEA-only, human-approved, off by default. See [PRIVACY.md](docs/PRIVACY.md#local-ai-not-third-party-ai).

## Local development

```bash
cp docker/.env.example docker/.env   # set CREDENTIAL_MASTER_KEY, see comment in the file
cd docker
docker compose up --build
```

- API: `http://localhost:8000` (health check at `/health`)
- Dashboard: `http://localhost:5173`

### Provisioning a tenant

There is no self-serve signup; tenants and their API keys are created via CLI (run from `backend/`, with the venv active and `DATABASE_URL` pointed at the running Postgres):

```bash
python scripts/create_tenant.py "Acme Corp"
# prints tenant_id and a one-time API key - enter both into the dashboard
```

To connect a tenant's Google Workspace (a service-account JSON with domain-wide delegation, see Project.md section 7):

```bash
python scripts/set_google_credential.py <tenant-id> service-account.json admin@acme.example
```

To connect a tenant's Microsoft Entra ID instead (an app registration with `Application.Read.All` + `Directory.Read.All` application permissions, admin-consented — read-only, no user data beyond service-principal/grant listing):

```bash
python scripts/set_entra_credential.py <tenant-id> <azure-tenant-id> <client-id> <client-secret>
# also sets the tenant's idp_type to "entra"
```

### Running the backend without Docker

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -e ".[dev]"
cp .env.example .env          # set DATABASE_URL and CREDENTIAL_MASTER_KEY
alembic upgrade head
uvicorn app.main:app --reload
```

### Running the frontend without Docker

```bash
cd frontend
npm install
npm run dev
```

### Migrations

```bash
cd backend
alembic revision --autogenerate -m "message"
alembic upgrade head
```

### Tests

```bash
cd backend
pytest
```

### Local-LLM enrichment (optional, off by default)

`ENRICHMENT_ENABLED=false` by default — the rest of the product works without the `enrichment` extra or a model file present. To enable it:

```bash
pip install -e ".[enrichment]"   # llama-cpp-python; needs a working C++ toolchain, no wheel is guaranteed for every platform
# download a small quantized instruct model (e.g. Qwen2.5-0.5B-Instruct GGUF Q4) and set in .env:
# ENRICHMENT_ENABLED=true
# LLM_MODEL_PATH=/path/to/model.gguf
```

## Production deployment notes

`docker/docker-compose.yml` is local-dev only (plain HTTP, dev-grade Postgres). Before running this for real:

- **TLS everywhere, HTTPS-only.** Terminate TLS at a reverse proxy / load balancer in front of the API and dashboard, and redirect HTTP to HTTPS. Terminating TLS is infrastructure work, but two application settings depend on it and are **not** safe at their defaults: set `SESSION_COOKIE_SECURE=true` (the Entra SSO session cookie `sa_session` is set with `secure=False` by default, so over plain HTTP it travels in the clear) and override `SESSION_SECRET`, which otherwise falls back to a known dev value that would let anyone forge a session. API-key-only deployments issue no cookie, but any deployment with SSO enabled does.
- **EEA-only hosting.** Host Postgres, the API, and any secrets manager in an EEA region; audit any new dependency added later for where it processes/stores data.
- **Secrets provider.** Swap `EnvSecretsProvider` (`app/core/secrets.py`) for one backed by your cloud secrets manager before setting a real `CREDENTIAL_MASTER_KEY` — don't run production off a plain environment variable.
- **Tenant/credential provisioning** stays a CLI/operator action (`scripts/create_tenant.py`, `scripts/set_google_credential.py`), not an HTTP endpoint — there is deliberately no self-serve signup in v1.
