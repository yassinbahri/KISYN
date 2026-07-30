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
    entries (real vendor client IDs aren't reliably public); populate them
    from observed grants as a tenant's catalogue matures.
    """
    entries = load_seed_entries(seed_file)
    existing = {e.slug: e for e in db.execute(select(CatalogEntry)).scalars()}

    for entry in entries:
        row = existing.get(entry["slug"])
        if row is None:
            db.add(CatalogEntry(**entry))
        else:
            for field, value in entry.items():
                setattr(row, field, value)
    db.commit()


def match_grant(
    catalog: list[CatalogEntry], app_identifier: str, domain: str | None = None
) -> CatalogEntry | None:
    """Deterministic match: oauth_client_ids first, then domain. No fuzzy/ML matching."""
    for entry in catalog:
        if app_identifier in entry.oauth_client_ids:
            return entry
    if domain:
        for entry in catalog:
            if domain in entry.domains:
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
