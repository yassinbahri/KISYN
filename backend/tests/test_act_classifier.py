from app.compliance.act_classifier import classify


def test_no_tags_is_unclassified() -> None:
    assert classify(set()) == "unclassified"


def test_any_high_risk_tag_dominates() -> None:
    assert classify({"general_productivity", "hr_recruitment"}) == "high"
    assert classify({"employee_monitoring"}) == "high"
    assert classify({"credit_scoring"}) == "high"
    assert classify({"biometric"}) == "high"
    assert classify({"law_enforcement"}) == "high"
    assert classify({"education_access"}) == "high"
    assert classify({"critical_infrastructure"}) == "high"


def test_customer_facing_alone_is_limited() -> None:
    assert classify({"customer_facing"}) == "limited"


def test_general_productivity_alone_is_minimal() -> None:
    assert classify({"general_productivity"}) == "minimal"
    assert classify({"none_of_above"}) == "minimal"


def test_high_risk_beats_limited_and_minimal_when_combined() -> None:
    assert classify({"customer_facing", "general_productivity", "biometric"}) == "high"
