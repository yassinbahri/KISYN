import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from html.parser import HTMLParser

import httpx

USER_AGENT = "ShadowAI-Enrichment-Bot/1.0 (compliance discovery tool; homepage only, no crawling)"

PROMPT_TEMPLATE = """You are helping a compliance officer classify a third-party SaaS vendor from its public homepage text. Extract what you can and respond with strict JSON only - no prose, no markdown code fences - matching exactly this shape:
{{"name": "...", "vendor": "...", "category": "...", "likely_ai_related": true, "risk_indicators": ["..."], "confidence": 0.0}}

Homepage text:
{page_text}
"""


def looks_like_domain(identifier: str) -> bool:
    """Same heuristic as app/pipeline/normalize.py::_extract_domain - opaque
    OAuth client IDs (no dot, or containing '@'/' ') aren't domains."""
    return "." in identifier and "@" not in identifier and " " not in identifier


class _VisibleTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in ("script", "style"):
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0:
            text = data.strip()
            if text:
                self._chunks.append(text)

    def text(self) -> str:
        return " ".join(self._chunks)


def extract_visible_text(html_content: str, max_chars: int = 2000) -> str:
    parser = _VisibleTextExtractor()
    parser.feed(html_content)
    collapsed = re.sub(r"\s+", " ", parser.text()).strip()
    return collapsed[:max_chars]


def fetch_public_page(domain: str, http_client: httpx.Client | None = None) -> str:
    """Homepage only, no crawling. Respecting robots.txt is a known
    follow-up, not implemented in this pass."""
    client = http_client or httpx.Client(
        timeout=10.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}
    )
    response = client.get(f"https://{domain}")
    response.raise_for_status()
    return response.text


@dataclass(frozen=True)
class DossierResult:
    parse_succeeded: bool
    raw_output: str
    name: str | None = None
    vendor: str | None = None
    category: str | None = None
    likely_ai_related: bool | None = None
    risk_indicators: list[str] = field(default_factory=list)
    confidence: float = 0.0


def _extract_json_object(text: str) -> dict:
    """LLMs sometimes wrap JSON in prose or code fences; grab the first {...} block."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise json.JSONDecodeError("no JSON object found in model output", text, 0)
    return json.loads(match.group(0))


def build_dossier(
    domain: str,
    generate_fn: Callable[[str], str],
    http_client: httpx.Client | None = None,
) -> DossierResult:
    """Fetches ONLY the vendor's public homepage (no personal/customer data
    ever enters this function) and asks a locally-running model to draft a
    suggested catalogue entry. Never raises on a malformed model response -
    a failed parse is a low-confidence result, not a crash."""
    page_html = fetch_public_page(domain, http_client)
    page_text = extract_visible_text(page_html)
    raw_output = generate_fn(PROMPT_TEMPLATE.format(page_text=page_text))

    try:
        parsed = _extract_json_object(raw_output)
        return DossierResult(
            parse_succeeded=True,
            raw_output=raw_output,
            name=parsed.get("name"),
            vendor=parsed.get("vendor"),
            category=parsed.get("category"),
            likely_ai_related=parsed.get("likely_ai_related"),
            risk_indicators=list(parsed.get("risk_indicators") or []),
            confidence=float(parsed.get("confidence") or 0.0),
        )
    except (json.JSONDecodeError, TypeError, ValueError):
        return DossierResult(parse_succeeded=False, raw_output=raw_output)
