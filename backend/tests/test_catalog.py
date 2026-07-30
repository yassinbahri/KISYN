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


def test_upsert_preserves_operator_added_oauth_client_ids() -> None:
    """The seed sync runs on every app start, so overwriting this field would
    wipe client ids an operator populated from observed grants."""
    with SessionLocal() as db:
        upsert_seed_catalog(db)
        entry = db.query(CatalogEntry).filter_by(slug="openai-chatgpt").one()
        seeded = list(entry.oauth_client_ids or [])
        entry.oauth_client_ids = [*seeded, "77185425430.apps.googleusercontent.com"]
        db.commit()

        upsert_seed_catalog(db)
        entry = db.query(CatalogEntry).filter_by(slug="openai-chatgpt").one()
        assert "77185425430.apps.googleusercontent.com" in entry.oauth_client_ids
        for cid in seeded:
            assert cid in entry.oauth_client_ids

        entry.oauth_client_ids = seeded
        db.commit()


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


# --- display-name pass -------------------------------------------------
# Real IdP identifiers are opaque (Google: *.apps.googleusercontent.com,
# Entra: GUID appIds) and the seed catalogue ships no oauth_client_ids, so
# these cases are what actually fires in production.


def test_match_by_display_name_for_opaque_google_client_id() -> None:
    catalog = _sample_catalog()
    match = match_grant(
        catalog,
        app_identifier="77185425430.apps.googleusercontent.com",
        domain=None,
        display_name="ChatGPT",
    )
    assert match is not None
    assert match.slug == "openai-chatgpt"


def test_match_by_display_name_for_entra_guid_app_id() -> None:
    catalog = _sample_catalog()
    match = match_grant(
        catalog,
        app_identifier="9f8e7d6c-1111-2222-3333-444455556666",
        domain=None,
        display_name="Notion AI",
    )
    assert match is not None
    assert match.slug == "notion-ai"


def test_display_name_match_ignores_case_and_whitespace() -> None:
    catalog = _sample_catalog()
    match = match_grant(
        catalog, app_identifier="opaque", domain=None, display_name="  notion   ai  "
    )
    assert match is not None
    assert match.slug == "notion-ai"


def test_display_name_match_does_not_use_vendor() -> None:
    """Vendor values are generic ("Notion", "Google", "Microsoft"), so
    matching them would misfile unrelated first-party apps — a "Notion"
    grant is the note-taking app, not necessarily Notion AI."""
    catalog = _sample_catalog()
    assert (
        match_grant(catalog, app_identifier="opaque", domain=None, display_name="Notion")
        is None
    )


def test_display_name_match_requires_exact_name() -> None:
    """Near-variants stay unknown; fuzzy_match_grant() surfaces them as an
    advisory suggestion for a human instead of silently assigning risk."""
    catalog = _sample_catalog()
    assert (
        match_grant(
            catalog,
            app_identifier="opaque",
            domain=None,
            display_name="ChatGPT Enterprise Connector",
        )
        is None
    )


def test_client_id_and_domain_take_priority_over_display_name() -> None:
    catalog = [
        CatalogEntry(
            slug="real",
            name="Real",
            vendor="Real",
            category="x",
            domains=["real.com"],
            oauth_client_ids=["client-real"],
            risk_level="high",
        ),
        CatalogEntry(
            slug="decoy",
            name="Decoy",
            vendor="Decoy",
            category="x",
            domains=[],
            oauth_client_ids=[],
            risk_level="low",
        ),
    ]
    by_id = match_grant(
        catalog, app_identifier="client-real", domain=None, display_name="Decoy"
    )
    assert by_id is not None and by_id.slug == "real"

    by_domain = match_grant(
        catalog, app_identifier="opaque", domain="real.com", display_name="Decoy"
    )
    assert by_domain is not None and by_domain.slug == "real"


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
