import httpx

from app.enrichment.dossier import build_dossier, extract_visible_text, looks_like_domain


def test_looks_like_domain() -> None:
    assert looks_like_domain("openai.com") is True
    assert looks_like_domain("opaque-client-id-12345") is False
    assert looks_like_domain("user@example.com") is False
    assert looks_like_domain("has a space.com") is False


def test_extract_visible_text_strips_tags_and_scripts() -> None:
    html = """
    <html><head><style>body { color: red; }</style></head>
    <body>
      <script>alert('hi');</script>
      <h1>Acme AI</h1>
      <p>We build helpful assistants.</p>
    </body></html>
    """
    text = extract_visible_text(html)
    assert "Acme AI" in text
    assert "helpful assistants" in text
    assert "color: red" not in text
    assert "alert" not in text


def test_extract_visible_text_truncates() -> None:
    html = "<p>" + ("word " * 1000) + "</p>"
    text = extract_visible_text(html, max_chars=50)
    assert len(text) == 50


def _mock_transport(html_body: str) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text=html_body)

    return httpx.MockTransport(handler)


def test_build_dossier_parses_valid_json_response() -> None:
    client = httpx.Client(transport=_mock_transport("<html><body><h1>Acme AI</h1></body></html>"))

    def fake_generate(prompt: str) -> str:
        assert "Acme AI" in prompt
        return '{"name": "Acme AI", "vendor": "Acme Inc", "category": "assistant", "likely_ai_related": true, "risk_indicators": ["broad data access"], "confidence": 0.8}'

    result = build_dossier("acme-ai.example", fake_generate, http_client=client)

    assert result.parse_succeeded is True
    assert result.name == "Acme AI"
    assert result.vendor == "Acme Inc"
    assert result.likely_ai_related is True
    assert result.risk_indicators == ["broad data access"]
    assert result.confidence == 0.8


def test_build_dossier_handles_malformed_json_without_crashing() -> None:
    client = httpx.Client(transport=_mock_transport("<html><body>hi</body></html>"))

    def fake_generate(prompt: str) -> str:
        return "sorry, I cannot help with that."

    result = build_dossier("example.com", fake_generate, http_client=client)

    assert result.parse_succeeded is False
    assert result.confidence == 0.0
    assert result.name is None
    assert "sorry" in result.raw_output


def test_build_dossier_extracts_json_wrapped_in_prose() -> None:
    client = httpx.Client(transport=_mock_transport("<html><body>hi</body></html>"))

    def fake_generate(prompt: str) -> str:
        return 'Sure, here you go:\n```json\n{"name": "Widget", "vendor": "Widget Co", "category": "tool", "likely_ai_related": false, "risk_indicators": [], "confidence": 0.4}\n```'

    result = build_dossier("example.com", fake_generate, http_client=client)

    assert result.parse_succeeded is True
    assert result.name == "Widget"
    assert result.likely_ai_related is False
