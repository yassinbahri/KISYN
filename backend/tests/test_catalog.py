from app.catalog.catalog import fuzzy_match_grant, load_seed_entries, match_grant, upsert_seed_catalog
from app.core.db import SessionLocal
from app.models.catalog_entry import CatalogEntry


def test_seed_file_has_required_fields() -> None:
    entries = load_seed_entries()
    assert 30 <= len(entries) <= 50
    slugs = {e["slug"] for e in entries}
    assert len(slugs) == len(entries), "slugs must be unique"
    for entry in entries:
        assert entry["risk_level"] in {"low", "medium", "high"}
        assert entry["domains"], f"{entry['slug']} has no domains"


def test_upsert_is_idempotent() -> None:
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        count_after_first = db.query(CatalogEntry).count()
        upsert_seed_catalog(db)
        count_after_second = db.query(CatalogEntry).count()
    assert count_after_first == count_after_second == len(load_seed_entries())


def test_match_by_oauth_client_id_takes_priority() -> None:
    catalog = [
        CatalogEntry(
            slug="a",
            name="A",
            vendor="A",
            category="x",
            domains=["a.com"],
            oauth_client_ids=["client-a"],
            risk_level="low",
        ),
        CatalogEntry(
            slug="b",
            name="B",
            vendor="B",
            category="x",
            domains=["shared.com"],
            oauth_client_ids=["client-b"],
            risk_level="high",
        ),
    ]
    match = match_grant(catalog, app_identifier="client-b", domain="shared.com")
    assert match is not None
    assert match.slug == "b"


def test_match_falls_back_to_domain() -> None:
    catalog = [
        CatalogEntry(
            slug="a",
            name="A",
            vendor="A",
            category="x",
            domains=["a.com"],
            oauth_client_ids=["client-a"],
            risk_level="low",
        ),
    ]
    match = match_grant(catalog, app_identifier="unknown-client", domain="a.com")
    assert match is not None
    assert match.slug == "a"


def test_no_match_returns_none() -> None:
    catalog = [
        CatalogEntry(
            slug="a",
            name="A",
            vendor="A",
            category="x",
            domains=["a.com"],
            oauth_client_ids=["client-a"],
            risk_level="low",
        ),
    ]
    assert match_grant(catalog, app_identifier="nope", domain="nope.com") is None


def _sample_catalog() -> list[CatalogEntry]:
    return [
        CatalogEntry(
            slug="openai-chatgpt",
            name="ChatGPT",
            vendor="OpenAI",
            category="General AI assistant",
            domains=["openai.com"],
            oauth_client_ids=[],
            risk_level="high",
        ),
        CatalogEntry(
            slug="notion-ai",
            name="Notion AI",
            vendor="Notion",
            category="Productivity AI",
            domains=["notion.so"],
            oauth_client_ids=[],
            risk_level="medium",
        ),
    ]


def test_fuzzy_match_finds_near_variant_display_name() -> None:
    catalog = _sample_catalog()
    result = fuzzy_match_grant(catalog, "ChatGPT Enterprise Connector")
    assert result is not None
    assert result.catalog_entry.slug == "openai-chatgpt"
    assert result.score >= 80


def test_fuzzy_match_returns_none_below_threshold() -> None:
    catalog = _sample_catalog()
    assert fuzzy_match_grant(catalog, "Totally Unrelated Widget") is None


def test_fuzzy_match_picks_best_of_multiple_candidates() -> None:
    catalog = _sample_catalog()
    result = fuzzy_match_grant(catalog, "Notion AI for Teams")
    assert result is not None
    assert result.catalog_entry.slug == "notion-ai"
