import json
from dataclasses import dataclass
from pathlib import Path

from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog_entry import CatalogEntry

SEED_FILE = Path(__file__).parent / "seed_catalog.json"


def load_seed_entries(seed_file: Path = SEED_FILE) -> list[dict]:
    return json.loads(seed_file.read_text(encoding="utf-8"))


def upsert_seed_catalog(db: Session, seed_file: Path = SEED_FILE) -> None:
    """Idempotently sync CatalogEntry rows to the seed dataset, keyed by slug.

    oauth_client_ids in the seed file are intentionally empty for most
    entries (real vendor client IDs aren't reliably public); an operator
    populates them from observed grants as a tenant's catalogue matures.
    Those operator-added ids are therefore UNIONed with the seed's, never
    overwritten — this runs on every app start (see main.py lifespan), so
    a plain overwrite would silently wipe them on the next restart.
    """
    entries = load_seed_entries(seed_file)
    existing = {e.slug: e for e in db.execute(select(CatalogEntry)).scalars()}

    for entry in entries:
        row = existing.get(entry["slug"])
        if row is None:
            db.add(CatalogEntry(**entry))
            continue
        for field, value in entry.items():
            if field == "oauth_client_ids":
                # Preserve ids learned since the last sync; keep seed order
                # first so the result is deterministic across restarts.
                learned = [cid for cid in (row.oauth_client_ids or []) if cid not in value]
                setattr(row, field, list(value) + learned)
            else:
                setattr(row, field, value)
    db.commit()


def _normalize_name(name: str) -> str:
    return " ".join(name.lower().split())


def match_grant(
    catalog: list[CatalogEntry],
    app_identifier: str,
    domain: str | None = None,
    display_name: str | None = None,
) -> CatalogEntry | None:
    """Deterministic match: oauth_client_ids, then domain, then exact
    (case/whitespace-insensitive) app name. No fuzzy/ML matching.

    The name pass matters because real IdPs hand us opaque identifiers —
    Google returns `*.apps.googleusercontent.com` client ids and Entra
    returns GUID appIds, neither of which is a domain — so with the seed's
    empty oauth_client_ids the first two passes cannot fire and every app
    would land in the "unknown" bucket. The IdP-supplied display name
    ("ChatGPT", "Notion AI") is the one identifying signal we reliably get.

    Matched on `name` only, never `vendor`: vendor values like "Google" or
    "Microsoft" are generic enough that a "Google Drive" grant would
    otherwise be misfiled as Gemini. Anything less exact than this stays
    unknown and is handled advisorily by fuzzy_match_grant().
    """
    for entry in catalog:
        if app_identifier in entry.oauth_client_ids:
            return entry
    if domain:
        for entry in catalog:
            if domain in entry.domains:
                return entry
    if display_name:
        target = _normalize_name(display_name)
        if target:
            for entry in catalog:
                if _normalize_name(entry.name) == target:
                    return entry
    return None


@dataclass(frozen=True)
class FuzzyMatch:
    catalog_entry: CatalogEntry
    score: float


def fuzzy_match_grant(
    catalog: list[CatalogEntry], display_name: str, threshold: float = 80.0
) -> FuzzyMatch | None:
    """Advisory-only "possible match" for apps the deterministic matcher
    couldn't place — e.g. "ChatGPT Enterprise Connector" vs. catalogue entry
    "ChatGPT". Uses lightweight string similarity (rapidfuzz), not an
    embedding model or LLM: the catalogue is ~35 entries, so a small local
    model would be pure overhead here. Callers must never use this to
    change an app's known/unknown status or its risk_level — it's a
    suggestion for a human to review, nothing else."""
    best: FuzzyMatch | None = None
    for entry in catalog:
        for candidate_name in (entry.name, entry.vendor):
            # WRatio (not token_sort_ratio): handles "ChatGPT Enterprise
            # Connector" vs. "ChatGPT" well (a real app name that's the
            # vendor name plus extra qualifier words) while still separating
            # genuinely unrelated names cleanly at this threshold.
            score = fuzz.WRatio(display_name, candidate_name)
            if score >= threshold and (best is None or score > best.score):
                best = FuzzyMatch(catalog_entry=entry, score=score)
    return best
