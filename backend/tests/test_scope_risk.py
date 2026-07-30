from app.compliance.scope_risk import score_scopes


def test_no_scopes_is_unclassified() -> None:
    result = score_scopes(set())
    assert result.tier == "unclassified"
    assert result.reasons == []


def test_google_mail_scope_is_high() -> None:
    result = score_scopes({"https://www.googleapis.com/auth/gmail.readonly"})
    assert result.tier == "high"
    assert "can read or send email" in result.reasons


def test_entra_mail_scope_is_high() -> None:
    result = score_scopes({"Mail.Read"})
    assert result.tier == "high"


def test_calendar_scope_is_medium() -> None:
    result = score_scopes({"Calendars.Read"})
    assert result.tier == "medium"


def test_openid_profile_only_is_low() -> None:
    result = score_scopes({"openid", "profile", "email"})
    assert result.tier == "low"


def test_high_risk_scope_dominates_when_combined_with_low() -> None:
    result = score_scopes({"openid", "profile", "https://www.googleapis.com/auth/contacts.readonly"})
    assert result.tier == "high"


def test_reasons_are_deduplicated() -> None:
    result = score_scopes({"Mail.Read", "Mail.ReadWrite", "gmail.send"})
    assert result.reasons.count("can read or send email") == 1


def test_unrecognized_scope_alone_is_unclassified() -> None:
    result = score_scopes({"some.custom.scope.we.dont.know"})
    assert result.tier == "unclassified"


# --- GitHub scopes (colon-style) ---
# Regression for a real gap found in a live demo: GitHub Copilot, granted
# `repo` by 77 users at an IT company, scored "unclassified" because the
# vocabulary only understood Google/Entra scopes.


def test_github_repo_scope_is_high() -> None:
    result = score_scopes({"read:user", "repo", "read:org"})
    assert result.tier == "high"
    assert "full control of repositories, including private source code" in result.reasons


def test_github_read_org_alone_is_medium() -> None:
    result = score_scopes({"read:org"})
    assert result.tier == "medium"


def test_github_read_user_alone_is_low() -> None:
    result = score_scopes({"read:user"})
    assert result.tier == "low"


def test_github_public_repo_is_not_flagged_as_full_repo() -> None:
    # `public_repo` (underscore-joined) must NOT match the `repo` keyword —
    # the word boundary means only the standalone `repo` scope counts as
    # full private-source access.
    result = score_scopes({"public_repo"})
    assert result.tier != "high"


# --- Org-wide directory / all-user reads (Google admin + MS Graph) ---
# Regression for the second live-demo gap: an app granted
# `admin.directory.user.readonly` (read every employee's profile) scored
# only "low" because nothing but openid/email/profile matched.


def test_google_admin_directory_read_is_high() -> None:
    result = score_scopes(
        {"openid", "email", "profile", "https://www.googleapis.com/auth/admin.directory.user.readonly"}
    )
    assert result.tier == "high"
    assert "can read the entire organisation's user directory" in result.reasons


def test_graph_directory_read_all_is_high() -> None:
    result = score_scopes({"Directory.Read.All"})
    assert result.tier == "high"


def test_graph_read_all_users_is_high() -> None:
    result = score_scopes({"User.Read.All"})
    assert result.tier == "high"
