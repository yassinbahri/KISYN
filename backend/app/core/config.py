from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"
    database_url: str = "postgresql+psycopg://shadowai:shadowai@localhost:5432/shadowai"
    dashboard_origins: list[str] = ["http://localhost:5173"]
    k_anonymity_threshold: int = 5
    # When true, scanning is blocked until the compliance notice records that
    # employee representatives were actually consulted (not merely that a
    # notice row exists). Default false preserves the "a record unlocks
    # scanning" behaviour; set true for deployments that must enforce the
    # Arbeidsmiljøloven §9-2 consultation step, not just document it.
    require_consultation: bool = False
    # Local-LLM "unknown app dossier" enrichment (app/enrichment/) - off by
    # default; the rest of the product must work with neither the model file
    # nor llama-cpp-python installed.
    enrichment_enabled: bool = False
    llm_model_path: str | None = None

    # --- Named-user SSO (Entra/Azure AD OIDC) ---
    # Secret used to sign the session cookie issued after a successful Entra
    # sign-in. MUST be overridden in any real deployment.
    session_secret: str = "dev-insecure-session-secret-change-me"
    # The audience Entra ID tokens must carry — the API's own app-registration
    # client id. Empty disables SSO token acceptance (API-key auth still works).
    entra_audience: str | None = None
    # Cookie flags: Secure must be true behind HTTPS in production.
    session_cookie_secure: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
