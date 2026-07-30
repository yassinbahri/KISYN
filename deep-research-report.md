# Autonomous AI Provider Data Residency Tracker for ShadowAI

## Executive summary

The right technical design for a daily-fresh AI Provider Data Residency Tracker is **not** a generic scraper and **not** an LLM extraction pipeline. For Norwegian and EU customers, the tracker should instead be built as a **deterministic evidence system**: it continuously discovers providers and products, fetches authoritative sources, extracts facts with parsers and rules, versions those facts over time, and publishes only evidence-backed changes into ShadowAI. That design is more defensible under GDPR, the EU AI Act, procurement scrutiny, and Norwegian workplace/privacy expectations than a black-box summarizer. ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2016/679/oj?utm_source=chatgpt.com))

The strongest architectural choice is to keep the tracker as an **internal control-plane service** and let ShadowAI consume a **read-only, signed event stream** plus a replicated read model for tenant-facing dashboards. That matches the baseline you have already built: ShadowAI and the Residency Tracker are physically separated, the current tracker already has deterministic fetch/diff/versioning, and your present gaps are mainly in source quality, evidence quality, and fact modeling rather than in basic crawling. fileciteturn0file0

A central lesson from current provider documentation is that “data residency” is not a provider-level yes/no property. OpenAI documents residency as a **project configuration option** with differences between storage, regional processing, supported endpoints, and system data; Azure distinguishes **global, data-zone, and regional** processing; AWS Bedrock distinguishes **in-region, geography-bounded cross-region, and global cross-region** inference; and Google distinguishes **global, regional, and multi-regional endpoints** with different residency implications. Any tracker that flattens these into a single provider score will produce false conclusions. ([platform.openai.com](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint?utm_source=chatgpt.com))

The recommended system therefore has five hard requirements. First, facts must be stored at the level of **provider → legal entity → product → offering channel → deployment mode → feature/model → geography**. Second, every fact must point to exact evidence: the document version, paragraph hash, byte offsets or character spans, and XPath or table coordinates. Third, freshness must be enforced using **HEAD/ETag/Last-Modified**, source-type schedules, and stale-source SLOs, with browser rendering used only as a bounded fallback. Fourth, provenance for legal domicile should come primarily from **GLEIF, BRIS, VIES, Brønnøysundregistrene, and national registries**, not from marketing pages. Fifth, ShadowAI should consume only **typed change events** such as “processing boundary changed from EU to global for Product X / Deployment Y,” never raw diffs or prose summaries. ([gleif.org](https://www.gleif.org/en/lei-data/gleif-api/?utm_source=chatgpt.com))

With this design, 100–500 providers and around 1,000 monitored URLs are operationally modest. Assuming rule-based extraction, conditional fetching, paragraph-level diffing, and browser fallback on a minority of pages, the system remains well within the capacity of a small Postgres-backed worker fleet. The main engineering challenge is not throughput. It is **source authority, scope precision, conflict handling, and legal-entity resolution**. That is exactly where the design below concentrates its complexity.

## Assumptions and regulatory frame

This report assumes the following unstated constraints. The tracker must be **LLM-free** for production extraction and labeling. Human review is permitted only for conflicts, missing authority, or parsing failure. The system is intended first for **Norwegian and EU customers** using ShadowAI, but the control-plane can monitor providers globally. The tracker is internal; ShadowAI is the customer-facing product. The implementation should favor boring, auditable components over maximal sophistication. These assumptions are consistent with the current codebase and operating model described in your uploaded technical record. fileciteturn0file0

The regulatory frame is broader than “where is the server.” GDPR still governs the underlying personal-data processing and cross-border transfers; the AI Act is now in staged application, with prohibitions and AI literacy already applicable, GPAI obligations already applicable, and the main general application date arriving on **2 August 2026**, while some high-risk deadlines extend further; Norwegian authorities are preparing implementation through the KI-loven, and Nkom has been assigned a central oversight role. For ShadowAI specifically, Norwegian workplace law on control measures remains relevant because data about employee tool use can become monitoring-adjacent if over-granular or poorly governed. ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2016/679/oj?utm_source=chatgpt.com))

The practical implication is that the tracker should not output a legal conclusion such as “GDPR compliant” or “AI Act compliant.” It should output a **sovereignty and residency evidence profile**, with explicit dimensions such as: legal domicile, contracting entity, at-rest boundary, processing boundary, abuse-monitoring retention, training usage, subprocessor geography, support-access geography, and deployment exceptions. That is much closer to what official provider material actually documents. OpenAI, for example, separates customer content from system data and distinguishes regional storage from regional processing; Google separates global endpoints from regional and multi-regional endpoints; Azure separates global, data zone, and regional processing; and AWS documents geography-bounded and global routing separately. ([platform.openai.com](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint?utm_source=chatgpt.com))

A final assumption concerns accessibility and procurement. Because ShadowAI is already sold to organizations and municipalities, tenant-facing UI that surfaces tracker data should continue to respect public-sector accessibility expectations in Norway, where WCAG 2.1 obligations remain part of the practical procurement landscape. The tracker control-plane can remain utilitarian, but the ShadowAI read model and dashboards should inherit the stronger accessibility posture. ([digdir.no](https://www.digdir.no/digitalisering-og-samordning/still-krav-i-trad-med-kommande-standardar-ved-nye-anskaffingar-av-ikt-loysingar/3134?utm_source=chatgpt.com))

## System architecture and autonomous discovery

The recommended architecture has three layers. The **control plane** discovers providers, sources, and legal entities; the **evidence plane** fetches, normalizes, versions, and parses documents; and the **publication plane** produces signed change events and ShadowAI-facing read models. This isolates low-level crawling from customer-facing interpretation and keeps tenant isolation inside ShadowAI, where it already belongs. fileciteturn0file0

```mermaid
flowchart LR
    subgraph Discovery
        A[Provider Candidate Feeds]
        B[Legal Entity Resolution]
        C[Source Onboarding]
    end

    subgraph Evidence
        D[Fetch Workers]
        E[Normalization]
        F[Document Versions]
        G[Rule Parsers]
        H[Fact Store]
        I[Conflict Engine]
    end

    subgraph Publication
        J[Change Detector]
        K[Signed Event Bus]
        L[ShadowAI Read Model Sync]
        M[ShadowAI UI]
    end

    A --> B --> C --> D
    D --> E --> F
    F --> G --> H
    H --> I --> J --> K --> L --> M
    F --> J
```

### Discovery and onboarding

Autonomous discovery should happen in three deterministic channels.

The first channel is **customer-observed discovery** from ShadowAI. If a tenant authorizes a new AI tool and the vendor is not yet in the tracker, ShadowAI should emit a provider candidate with normalized brand name, domains, OAuth client IDs, marketplace identifiers, and first-seen date. This is the most commercially important feed because it discovers tools that are actually entering your customers’ environments. It also avoids the vanity problem of monitoring many AI firms that no customer uses. This aligns with how ShadowAI already detects tools today through identity-provider grants. fileciteturn0file0

The second channel is **registry and catalog discovery**. This is where GLEIF becomes unusually valuable. GLEIF offers both an API and Golden Copy / delta files, updated three times daily, which can be searched for new LEIs or changes to legal-entity reference data. Brønnøysundregistrene exposes open APIs for Norwegian entities, and BRIS makes EU-wide company information available through the business-register interconnection system. VIES can validate EU VAT identifiers, though the Commission notes it is a search engine over national databases rather than a canonical database itself. Taken together, these let you discover or verify legal entities and their identifiers before you even decide which provider pages to crawl. ([gleif.org](https://www.gleif.org/en/lei-data/gleif-api/?utm_source=chatgpt.com))

The third channel is **provider and cloud ecosystem discovery**. This feed should watch authoritative model and product surfaces such as Azure Foundry model catalogs and region pages, AWS Bedrock documentation, Google Vertex AI release notes and model locations, provider trust centers, provider release notes, and official API/SDK docs. These are not as authoritative for legal domicile as registries, but they are often the earliest place where new data-boundary or deployment choices appear. OpenAI’s own data residency pages, for instance, have accumulated multiple dated updates as the scope of residency changed over time; Google Vertex release notes and Azure region-support pages change as features move between regions; and AWS states that some global inference profile destination regions can change over time. ([openai.com](https://openai.com/index/introducing-data-residency-in-europe/?utm_source=chatgpt.com))

A provider should not be considered onboarded until the system has resolved four objects: a canonical provider slug, at least one legal entity candidate, at least one product tree, and at least one authoritative source portfolio. If any of those remain unresolved, the provider enters `pending_authority` rather than silently landing in `unknown`.

### Candidate source comparison

The table below reflects the recommended priority order for initial onboarding. Reliability scores are architectural recommendations, but the source characteristics and update mechanisms come from the official systems themselves. ([gleif.org](https://www.gleif.org/en/lei-data/gleif-api/?utm_source=chatgpt.com))

| Source family | Typical content | Reliability for domicile | Reliability for processing boundary | Update pattern | Automation notes |
|---|---|---:|---:|---|---|
| GLEIF API + Golden Copy/Delta | LEI, legal name, address, relationships | Very high | Low | API plus delta files three times daily ([gleif.org](https://www.gleif.org/en/lei-data/gleif-api/?utm_source=chatgpt.com)) | Best first stop for legal-entity normalization |
| National business registries | Org no., legal form, registered address, status | Very high | Low | Often near real-time or daily; Brønnøysund has open entity endpoints ([data.brreg.no](https://data.brreg.no/enhetsregisteret/api/dokumentasjon/en/index.html?utm_source=chatgpt.com)) | Build per-country adapters where possible |
| BRIS / e-Justice | Cross-border EU company information | High | Low | Registry-driven; operational since 2017 ([commission.europa.eu](https://commission.europa.eu/topics/business-and-industry/doing-business-eu/company-law-and-corporate-governance_en?utm_source=chatgpt.com)) | More authoritative than websites, but less API-friendly in practice |
| VIES | VAT validity and association checks | Medium-high | Low | Query-time federation over national VAT systems; SOAP and REST are available ([europa.eu](https://europa.eu/youreurope/business/taxation/vat/check-vat-number-vies/index_en.htm?utm_source=chatgpt.com)) | Use as corroboration, not sole proof |
| Provider legal notice / imprint / terms | High | Medium | As changed by provider | Essential when registries are absent or incomplete |
| Provider data controls / trust center | Medium | Very high | As changed by provider | Strongest product-policy source |
| Cloud region/model APIs and docs | Low | Very high | Often near-release | Best source for deployment-mode facts |
| Blogs / changelogs / release notes | Low-medium | Medium-high | Frequent | Can create `announced` facts, not authoritative overrides |

### Source portfolio per product

Each **product** should have a declared source portfolio, not a random list of URLs. A minimal product portfolio should include:

| Source class | Mandatory | Scope | Examples of fact types |
|---|---|---|---|
| Legal notice / company page | Yes, provider-level | Provider / legal entity | registered address, company form, registry number |
| Terms / commercial terms | Yes | Offering channel | contracting entity, governing law, service scope |
| Privacy / enterprise privacy | Yes | Product | controller/processor posture, training defaults, retention |
| Data controls / residency page | Yes if product exists | Deployment / feature | at-rest region, processing region, eligibility, exceptions |
| Trust center / compliance page | Strongly recommended | Product / org | ISO, SOC 2, DPA availability, HIPAA eligibility |
| Subprocessor list | Strongly recommended | Product / org | subprocessor geography, processor chains |
| Region or deployment matrix | Yes where hosted | Model/deployment/geography | supported regions, zone types, routing semantics |
| Release notes / changelog | Yes | Product / feature | announced vs GA changes |
| Status page | Optional | Service | outage-induced regional failover behavior |
| Support / help pages | Optional | Product | carve-outs, practical limitations |

Every source row should include `authority_rank`, `scope_level`, `parser_type`, `max_healthy_age`, `expected_language`, `requires_browser`, and `fact_types_allowed`. A release note may create an `announced` fact, but it must not silently supersede a contradictory contractual term.

## Fetching, normalization, deterministic extraction, and evidence

### Fetch strategies

The default fetch path should be **HEAD → conditional GET → browser fallback**, in that order.

For each source, store the last `etag`, `last_modified`, and `content_digest`. On each due run:

1. issue `HEAD` where the host supports it,
2. compare `ETag` and `Last-Modified`,
3. if changed or unavailable, issue `GET`,
4. if the result is clearly incomplete, run a bounded Playwright fetch,
5. normalize and hash the rendered main content.

This strategy matters because provider pages change often, but not uniformly. OpenAI’s Europe residency page has multiple dated updates; AWS explicitly notes that some global cross-region profiles can change over time; and Google Vertex release notes add regional availability on an ongoing basis. You want to detect those changes without redownloading or reprocessing unchanged pages unnecessarily. ([openai.com](https://openai.com/index/introducing-data-residency-in-europe/?utm_source=chatgpt.com))

A source should be escalated to browser mode only after deterministic failure checks such as:

- body too short,
- page title mismatch,
- obvious “enable JavaScript” shell,
- known bot-challenge markers,
- missing expected XPath anchors,
- or normalized text shrinking by more than, say, 80% compared with the previous healthy version.

Because the system is LLM-free, browser fallback should still end in deterministic HTML parsing. The browser is only for **rendering**, not interpretation.

A minimal worker skeleton in Python looks like this:

```python
async def fetch_source(src: Source) -> FetchResult:
    head = await try_head(src.url)
    if not_modified(head, src.etag, src.last_modified):
        return FetchResult(status="not_modified")

    resp = await http_get(src.url, headers=conditional_headers(src))
    if looks_incomplete(resp):
        html = await playwright_render(src.url, wait_for=src.wait_for_selector)
        mode = "browser"
    else:
        html = resp.text
        mode = "http"

    return FetchResult(
        status="ok",
        mode=mode,
        status_code=resp.status_code if resp else 200,
        headers=extract_cache_headers(resp),
        body=html,
    )
```

### Content normalization

Normalization should be deterministic and reversible enough that every fact can be tied back to exact evidence. The normalized representation should contain:

- cleaned HTML,
- canonical text blocks,
- tables as structured JSON,
- heading hierarchy,
- XPath per block,
- source language,
- paragraph hashes,
- and a mapping from normalized character offsets back to original HTML offsets.

A practical pipeline is:

- `lxml` or `selectolax` for fast parsing,
- `readability-lxml` or a custom boilerplate stripper for content isolation,
- `justext` to remove nav/footer boilerplate where needed,
- `pandas.read_html` for tables,
- `ftfy` and Unicode NFKC normalization for text cleanup,
- and `langdetect` or `cld3` only for language routing, not interpretation.

The tracker should preserve both raw and normalized forms. Raw is the legal record. Normalized is the parsing substrate.

### Deterministic extraction rules and parsers

The system should use a **rule bundle** per fact type. Each bundle can contain regexes, XPath rules, table selectors, keyword windows, and validation routines. A fact is accepted only if:

- a parser matched,
- the source is allowed for that fact type,
- no hard negation or scope conflict exists,
- and post-validation succeeds.

An example rule bundle for domicile evidence:

```python
VAT_PREFIXES = r"(AT|BE|BG|CY|CZ|DE|DK|EE|EL|ES|FI|FR|HR|HU|IE|IT|LT|LU|LV|MT|NL|PL|PT|RO|SE|SI|SK|NO|IS|LI)"

REGEX_VAT = re.compile(
    rf"\b(?:VAT(?:\s+number|\s+no\.?|\s+ID)?|MwSt|TVA|USt-IdNr\.?)\s*[:#-]?\s*{VAT_PREFIXES}[A-Z0-9]{{6,14}}\b",
    re.IGNORECASE,
)

REGEX_REGISTER = re.compile(
    r"\b(?:R\.C\.S\.|Handelsregister|Registre du commerce|KVK|Org\.nr|Foretaksregisteret|Companies House)\b",
    re.IGNORECASE,
)

REGEX_REGISTERED_ADDRESS = re.compile(
    r"\b(?:registered office|registered address|registered offices at|head office|principal place of business)\b",
    re.IGNORECASE,
)
```

A conflict-safe acceptance function would require the match to occur within a paragraph that also contains a **self-anchor** such as the provider legal name or a pronoun pattern clearly referring to the provider, and would reject matches inside subprocessor sections or third-party contract annexes.

An example rule for OpenAI-like residency matrices should parse tables, not prose. OpenAI documents region, regional storage, regional processing, domain prefixes, and prerequisites in a structured table, which is exactly the kind of source that should be consumed via HTML table parsing rather than regex. ([platform.openai.com](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint?utm_source=chatgpt.com))

```python
def parse_residency_matrix(df: pd.DataFrame) -> list[FactCandidate]:
    cols = [c.strip().lower() for c in df.columns]
    required = {"region", "regional storage", "regional processing"}
    if not required.issubset(cols):
        return []

    out = []
    for _, row in df.iterrows():
        region = row["region"]
        out.append(FactCandidate(
            fact_type="regional_storage",
            subject_scope={"region": region},
            value=parse_yes_no(row["regional storage"]),
            evidence=row.to_dict(),
        ))
        out.append(FactCandidate(
            fact_type="regional_processing",
            subject_scope={"region": region},
            value=parse_yes_no(row["regional processing"]),
            evidence=row.to_dict(),
        ))
    return out
```

For Azure, the parser should target deployment-type comparison tables and map rows such as `Global`, `Data Zone`, and `Regional` into normalized enumerations. Microsoft explicitly documents that data stored at rest remains in the designated geography while processing location varies by deployment type. ([learn.microsoft.com](https://learn.microsoft.com/lt-lt/azure/ai-foundry/openai/how-to/deployment-types?utm_source=chatgpt.com))

For AWS Bedrock, the parser should recognize three different routing semantics:

- `in_region`,
- `geo_scoped_cross_region`,
- `global_cross_region`.

AWS also explicitly notes that destination region lists for global profiles can change over time, while geography-tied profiles such as EU will not. That means the tracker should create both **routing mode facts** and **destination-set facts**, versioned separately. ([docs.aws.amazon.com](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html?utm_source=chatgpt.com))

For Google, the parser should distinguish endpoint classes:

- `global_endpoint`,
- `regional_endpoint`,
- `multi_regional_endpoint`,
- and, where relevant, older `locational_endpoint`.

Google’s security/compliance docs explain that global endpoints do not provide regional isolation, while regional and multi-regional endpoints keep request handling within the specified region or jurisdiction. ([docs.cloud.google.com](https://docs.cloud.google.com/docs/security/compliance/endpoints?utm_source=chatgpt.com))

### Evidence linking

Every fact must point to exact evidence. The recommendation is to store:

- `document_version_id`,
- `block_id`,
- `xpath`,
- `table_id` and cell coordinates where relevant,
- `char_start` and `char_end` in normalized text,
- `orig_byte_start` and `orig_byte_end` in raw HTML if obtainable,
- `paragraph_hash`,
- and an `evidence_excerpt`.

That yields a stable UI pattern:

> “Regional processing = EU”  
> Source: Data Controls page → table `#regional-data-residency-capabilities` → row `Europe` → cell `Regional processing`  
> Version: 2026-07-27T03:15Z  
> XPath: `//table[2]/tbody/tr[2]/td[3]`

This is the difference between an audit trail and a claim.

## Temporal fact model, change detection, validation, and storage

### Knowledge model

The core schema should represent the following hierarchy:

```mermaid
flowchart TD
    P[Provider]
    LE[Legal Entity]
    PR[Product]
    OC[Offering Channel]
    DM[Deployment Mode]
    MF[Model or Feature]
    G[Geography]

    P --> LE
    P --> PR
    PR --> OC
    OC --> DM
    DM --> MF
    DM --> G
```

The minimal fact-type taxonomy should include:

- `legal_domicile_country`
- `registered_address`
- `contracting_entity`
- `service_provider_entity`
- `registry_identifier`
- `vat_identifier`
- `lei`
- `at_rest_boundary`
- `processing_boundary`
- `inference_routing_mode`
- `destination_region_set`
- `training_default`
- `training_opt_in`
- `abuse_monitoring_retention_days`
- `zero_data_retention_available`
- `subprocessor_geography`
- `support_access_geography`
- `cmek_available`
- `dpa_available`
- `certification`
- `announced_effective_date`

Statuses should be normalized, for example:

- `verified_yes`
- `verified_no`
- `conditional`
- `partial`
- `announced`
- `deprecated`
- `conflicting`
- `unknown`

Confidence should remain **deterministic**, not probabilistic in an ML sense. A useful model is rule-based confidence bands:

- `1.00` for authoritative structured registry/API records,
- `0.95` for exact table cells in official provider docs,
- `0.85` for exact prose matches in authoritative docs with strong self-anchors,
- `0.60` for support/community pages,
- `0.00` until conflict resolution if contradictory authoritative sources coexist.

### Temporal Postgres schema

The tracker should store raw evidence, parsed facts, and time validity separately. The following schema is intentionally normalized and control-plane oriented.

```sql
CREATE TABLE provider (
    id                  BIGSERIAL PRIMARY KEY,
    slug                TEXT NOT NULL UNIQUE,
    display_name        TEXT NOT NULL,
    homepage_url        TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE legal_entity (
    id                  BIGSERIAL PRIMARY KEY,
    provider_id         BIGINT NOT NULL REFERENCES provider(id),
    legal_name          TEXT NOT NULL,
    country_code        TEXT,
    registration_number TEXT,
    vat_number          TEXT,
    lei                 TEXT,
    source_of_truth     TEXT, -- gleif, brreg, bris, provider_legal_notice, ...
    UNIQUE (provider_id, legal_name)
);

CREATE TABLE product (
    id                  BIGSERIAL PRIMARY KEY,
    provider_id         BIGINT NOT NULL REFERENCES provider(id),
    slug                TEXT NOT NULL,
    display_name        TEXT NOT NULL,
    product_type        TEXT NOT NULL, -- api, web_app, enterprise, cloud_marketplace
    UNIQUE (provider_id, slug)
);

CREATE TABLE source (
    id                  BIGSERIAL PRIMARY KEY,
    provider_id         BIGINT NOT NULL REFERENCES provider(id),
    product_id          BIGINT REFERENCES product(id),
    source_class        TEXT NOT NULL, -- privacy, legal_notice, trust_center, regions, changelog
    authority_rank      SMALLINT NOT NULL,
    url                 TEXT NOT NULL,
    parser_type         TEXT NOT NULL,
    max_healthy_age_h   INTEGER NOT NULL,
    requires_browser    BOOLEAN NOT NULL DEFAULT false,
    enabled             BOOLEAN NOT NULL DEFAULT true,
    UNIQUE (url)
);

CREATE TABLE document_version (
    id                  BIGSERIAL PRIMARY KEY,
    source_id           BIGINT NOT NULL REFERENCES source(id),
    fetched_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    http_status         INTEGER,
    fetch_mode          TEXT NOT NULL, -- http, browser
    etag                TEXT,
    last_modified       TEXT,
    raw_sha256          BYTEA NOT NULL,
    norm_sha256         BYTEA NOT NULL,
    body_raw            BYTEA NOT NULL,
    body_text           TEXT NOT NULL,
    body_html_norm      TEXT,
    language_code       TEXT,
    is_parseable        BOOLEAN NOT NULL DEFAULT true
);

CREATE TABLE content_block (
    id                  BIGSERIAL PRIMARY KEY,
    document_version_id BIGINT NOT NULL REFERENCES document_version(id) ON DELETE CASCADE,
    block_type          TEXT NOT NULL, -- heading, paragraph, table, list
    ordinal             INTEGER NOT NULL,
    xpath               TEXT,
    text_content        TEXT,
    paragraph_hash      BYTEA,
    char_start          INTEGER,
    char_end            INTEGER,
    UNIQUE (document_version_id, ordinal)
);

CREATE TABLE fact (
    id                  BIGSERIAL PRIMARY KEY,
    fact_type           TEXT NOT NULL,
    subject_provider_id BIGINT REFERENCES provider(id),
    subject_product_id  BIGINT REFERENCES product(id),
    subject_entity_id   BIGINT REFERENCES legal_entity(id),
    subject_scope_json  JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE fact_version (
    id                  BIGSERIAL PRIMARY KEY,
    fact_id             BIGINT NOT NULL REFERENCES fact(id) ON DELETE CASCADE,
    status              TEXT NOT NULL,
    value_json          JSONB NOT NULL,
    confidence          NUMERIC(4,3) NOT NULL,
    valid_from          TIMESTAMPTZ NOT NULL,
    valid_until         TIMESTAMPTZ,
    observed_at         TIMESTAMPTZ NOT NULL,
    published_at        TIMESTAMPTZ,
    announced_at        TIMESTAMPTZ,
    effective_from      TIMESTAMPTZ,
    source_document_id  BIGINT NOT NULL REFERENCES document_version(id),
    supersedes_id       BIGINT REFERENCES fact_version(id)
);

CREATE TABLE evidence_link (
    id                  BIGSERIAL PRIMARY KEY,
    fact_version_id     BIGINT NOT NULL REFERENCES fact_version(id) ON DELETE CASCADE,
    document_version_id BIGINT NOT NULL REFERENCES document_version(id),
    content_block_id    BIGINT REFERENCES content_block(id),
    xpath               TEXT,
    char_start          INTEGER,
    char_end            INTEGER,
    excerpt             TEXT NOT NULL
);

CREATE TABLE fact_conflict (
    id                  BIGSERIAL PRIMARY KEY,
    fact_id             BIGINT NOT NULL REFERENCES fact(id),
    left_fact_version_id BIGINT NOT NULL REFERENCES fact_version(id),
    right_fact_version_id BIGINT NOT NULL REFERENCES fact_version(id),
    conflict_reason     TEXT NOT NULL,
    detected_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
    resolved_at         TIMESTAMPTZ
);
```

Recommended indexes:

```sql
CREATE INDEX idx_source_due ON source (enabled, max_healthy_age_h);
CREATE INDEX idx_doc_source_fetched ON document_version (source_id, fetched_at DESC);
CREATE INDEX idx_block_doc_hash ON content_block (document_version_id, paragraph_hash);
CREATE INDEX idx_fact_lookup ON fact (fact_type, subject_provider_id, subject_product_id);
CREATE INDEX idx_fact_version_current ON fact_version (fact_id, valid_until) WHERE valid_until IS NULL;
CREATE INDEX idx_fact_value_gin ON fact_version USING GIN (value_json);
CREATE INDEX idx_fact_scope_gin ON fact USING GIN (subject_scope_json);
```

### pgvector usage

`pgvector` should be **optional**, not on the correctness path. Its best use here is for:

- near-duplicate source detection,
- paragraph-template clustering,
- and analyst search across evidence.

The extension supports exact and approximate vector search and HNSW / IVFFlat indexes; but for this tracker, use it only as a convenience layer over deterministic parsing, never as a replacement for it. ([github.com](https://github.com/pgvector/pgvector?utm_source=chatgpt.com))

A modest optional schema:

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE block_embedding (
    content_block_id BIGINT PRIMARY KEY REFERENCES content_block(id) ON DELETE CASCADE,
    embedding vector(384) NOT NULL
);

CREATE INDEX idx_block_embedding_hnsw
ON block_embedding USING hnsw (embedding vector_cosine_ops);
```

The embedding can come from a local, non-LLM sentence encoder if you want semantic search for analysts. If you want strict LLM-free purity, omit this entirely. The deterministic system still works.

### Change detection

Change detection should happen at three levels:

- **document-level** via raw and normalized hashes,
- **paragraph-level** via `paragraph_hash`,
- **fact-level** via normalized fact tuple comparison.

The essential rule is: **only changed paragraphs are reparsed**. If a page changes only in navigation chrome or unrelated sections, you avoid unnecessary fact churn. This matters because provider pages are dynamic. OpenAI’s data-residency pages add updates over time; AWS can change global profile destination sets; Google and Azure change region support regularly. ([openai.com](https://openai.com/index/introducing-data-residency-in-europe/?utm_source=chatgpt.com))

A robust diff algorithm:

1. normalize into blocks,
2. hash each block,
3. align old and new blocks by heading path plus similarity,
4. reparse only added/changed blocks,
5. recompute facts whose evidence set intersects changed blocks,
6. open-ended current fact versions by setting `valid_until`,
7. insert new fact versions.

### Validation and QA

Validation should not be a single “confidence” field. It should be a pipeline:

- **schema validation** for extracted candidate shape,
- **source-authority validation** for allowed source class,
- **scope validation** for subject applicability,
- **evidence validation** that the excerpt exactly exists,
- **cross-source reconciliation** against stronger sources,
- **registry corroboration** where applicable,
- and **golden-corpus tests**.

A golden corpus should include at least:

- 200 legal-entity pages,
- 200 residency/data-control pages,
- 100 region/deployment matrices,
- 100 negative pages that look plausible but are irrelevant,
- and all historically discovered false positives from your production runs.

The control-plane should publish only if either:

- there is a single authoritative fact, or
- multiple sources agree, or
- a deterministic precedence rule resolves the difference.

Everything else becomes `conflicting` and is queued for human review.

### Failure modes and mitigations

| Failure mode | Likely cause | Mitigation |
|---|---|---|
| Legal page found but is just a TOC | Link discovery hit an index page | Require strong legal-entity markers before accepting source as domicile-authoritative |
| Cloudflare / bot challenge | Honest HTTP client blocked | Mark source `browser_eligible`; if browser still fails, `stale_external_block` alert |
| Marketing page misclassified as company page | Weak keyword discovery | Source acceptance rules must require address/registry/VAT/legal markers |
| False domicile from subprocessor mention | Prose contains third-party address | Require self-anchor plus section-scope check |
| “Global” page interpreted as “EU” because endpoint text mentions both | Weak regex boundary | Use source-specific table parsers and negation windows |
| Regional matrix changed but no fact update | Table parser broke | Add parser health checks per source class and golden tests |
| Freshness appears OK but page is empty shell | HTTP 200 with JS shell | Compare DOM/text length and expected XPath anchors; escalate to browser |
| Conflicting provider docs | Docs and terms diverge | Preserve both, mark `conflicting`, human review only |

## Scheduler, SLOs, APIs, ShadowAI integration, and UI

### Scheduler and freshness SLOs

A Postgres-backed scheduler is sufficient for 1,000 monitored URLs. You do not need Celery or Kafka at this scale. Use a `job_run` table with leases and `FOR UPDATE SKIP LOCKED`, plus one long-running scheduler process and N fetch workers.

Recommended SLOs:

- **critical product-policy sources**: checked within 24 hours,
- **release notes / changelogs**: checked within 6 hours,
- **registry corroboration**: checked within 24 hours,
- **stale source incident**: if `now - last_successful_fetch > 2 * max_healthy_age`,
- **freshness audit**: nightly.

Example lease query:

```sql
WITH next_jobs AS (
    SELECT id
    FROM source
    WHERE enabled = true
      AND next_check_at <= now()
    ORDER BY priority DESC, next_check_at ASC
    FOR UPDATE SKIP LOCKED
    LIMIT 20
)
UPDATE source
SET lease_owner = :worker_id,
    lease_expires_at = now() + interval '5 minutes'
WHERE id IN (SELECT id FROM next_jobs)
RETURNING *;
```

Recommended frequencies:

| Source type | Frequency | Lease timeout | Per-domain concurrency | Why |
|---|---:|---:|---:|---|
| Provider legal notice / terms | 24h | 5m | 2 | Low volatility, high authority |
| Data controls / residency page | 12h | 5m | 2 | High business relevance |
| Trust center / subprocessors | 24h | 5m | 2 | Moderate change rate |
| Region / deployment matrix | 6h | 5m | 2 | Can change with launches |
| Release notes / changelog | 3h | 5m | 2 | Earliest signal for upcoming changes |
| GLEIF delta | 8h | 2m | n/a | Matches published cadence ([gleif.org](https://www.gleif.org/en/lei-data/gleif-golden-copy?utm_source=chatgpt.com)) |
| BRReg / national registry checks | 24h | 2m | n/a | Registry corroboration |
| VIES validation | 24h or on-demand | 2m | n/a | Best as corroboration, not constant polling ([europa.eu](https://europa.eu/youreurope/business/taxation/vat/check-vat-number-vies/index_en.htm?utm_source=chatgpt.com)) |

### REST, GraphQL, and webhooks

Use REST for operational APIs and GraphQL only for analyst UI composition. The system events should be REST-delivered webhooks with signatures.

Suggested REST surface:

```text
GET  /providers
GET  /providers/{provider_slug}
GET  /providers/{provider_slug}/facts
GET  /providers/{provider_slug}/timeline
GET  /products/{product_id}
GET  /sources/{source_id}/versions
GET  /documents/{document_version_id}/diff/{other_version_id}
GET  /conflicts
POST /reconcile/{conflict_id}
POST /webhooks/test
```

A provider profile response:

```json
{
  "provider": "openai",
  "display_name": "OpenAI",
  "entities": [
    {
      "legal_name": "OpenAI OpCo, LLC",
      "country_code": "US",
      "lei": null,
      "confidence": 0.95
    }
  ],
  "products": [
    {
      "slug": "api-platform",
      "display_name": "API Platform",
      "current_profile": {
        "processing_boundary": {
          "status": "conditional",
          "value": {"regions": ["EU"], "mode": "project_config"},
          "confidence": 0.95
        },
        "training_default": {
          "status": "verified_no",
          "value": false,
          "confidence": 0.95
        },
        "abuse_monitoring_retention_days": {
          "status": "verified_yes",
          "value": 30,
          "confidence": 0.95
        }
      }
    }
  ]
}
```

A signed change event contract for ShadowAI:

```json
{
  "event_id": "evt_01JZ...",
  "event_type": "fact.changed",
  "occurred_at": "2026-07-28T06:15:00Z",
  "provider_slug": "aws",
  "product_slug": "bedrock",
  "scope": {
    "deployment_mode": "cross_region_inference",
    "geography": "EU"
  },
  "fact_type": "destination_region_set",
  "old_value": {
    "regions": ["eu-west-1", "eu-central-1"]
  },
  "new_value": {
    "regions": ["eu-west-1", "eu-central-1", "eu-west-3"]
  },
  "status": "verified_yes",
  "confidence": 0.95,
  "effective_from": "2026-07-28T00:00:00Z",
  "evidence": [
    {
      "document_version_id": 99128,
      "source_class": "region_matrix",
      "excerpt": "The destination Regions for Global inference profile include all commercial AWS Regions."
    }
  ],
  "signature": "base64-ed25519-signature"
}
```

### ShadowAI integration model

ShadowAI should treat the tracker as a **central policy intelligence source**, not as a raw content provider.

The recommended sync model is:

1. tracker emits signed change events,
2. ShadowAI validates signature and schema,
3. ShadowAI materializes a tenant-local read model,
4. policies or dashboards join vendor usage to latest residency facts,
5. alerts fire only when a tenant is actually affected by that vendor/product/deployment.

This lets ShadowAI answer questions such as:

- “Show me all used AI providers where domicile is outside EEA.”
- “Show me tools that moved from EU-only processing to geography-bounded routing.”
- “Show me providers used by HR where training default is not clearly disabled.”

Because Norwegian workplace law is sensitive to control measures and monitoring, ShadowAI should default to **organization-level and cohort-level** compliance views rather than employee-level residency-enrichment views, unless a tenant has the stronger legal basis and governance workflow already present in your system. ([arbeidstilsynet.no](https://www.arbeidstilsynet.no/regelverk/lover/arbeidsmiljoloven--aml/?utm_source=chatgpt.com))

### UI and UX

The best customer-facing model is a **profile + timeline**, not a score.

Each provider/product page in ShadowAI should show:

- legal entity facts,
- product and deployment scopes,
- current residency profile,
- exact evidence,
- active conflicts,
- and a timeline of changes.

A timeline view should distinguish:

- `observed` date,
- `published` date if available,
- `effective_from`,
- and `superseded` date.

```mermaid
gantt
    dateFormat  YYYY-MM-DD
    title Change lifecycle for a residency fact

    section Source
    Provider publishes updated doc     :a1, 2026-07-10, 1d
    Tracker fetches and versions       :a2, 2026-07-10, 1d
    Deterministic parse & reconcile    :a3, 2026-07-10, 1d

    section Fact
    Fact marked announced              :b1, 2026-07-10, 20d
    Effective date reached             :milestone, 2026-08-01, 0d
    Fact becomes current               :b2, 2026-08-01, 30d

    section ShadowAI
    Signed event emitted               :c1, 2026-07-10, 1d
    Tenant read model updated          :c2, 2026-07-10, 1d
    Customer alert if in use           :c3, 2026-07-10, 1d
```

The analyst console in the tracker can stay dense and technical. The ShadowAI UI should be opinionated, accessible, and evidence-first.

## Security, deployment, monitoring, costs, and implementation roadmap

### Security, RBAC, and tenant isolation

The control-plane tracker should be internal-only and single-tenant from an operator perspective. ShadowAI remains the multi-tenant surface. This reduces risk substantially because raw fetched documents, legal conflicts, and operational failures never need to be exposed directly to customers. That separation also matches your current implementation. fileciteturn0file0

Security recommendations:

- control-plane auth with OIDC plus hardware-backed admin MFA,
- service-to-service auth using mTLS or signed JWTs,
- Ed25519 signatures on emitted change events,
- encrypted secrets via cloud KMS or Vault,
- row-level security only in ShadowAI, not necessarily in tracker,
- immutable audit log for fact overrides, conflict resolutions, and source disablements,
- object storage with versioning for raw documents,
- database least privilege,
- allow-list egress if you run in a high-assurance environment.

For ShadowAI, keep the existing posture of tenant isolation, audit logs, privacy-preserving aggregation, and governance workflows; that is especially important in Norway where control-measure obligations and employee privacy remain salient. ([arbeidstilsynet.no](https://www.arbeidstilsynet.no/regelverk/lover/arbeidsmiljoloven--aml/?utm_source=chatgpt.com))

### Deployment and operations

A pragmatic stack:

- **API**: FastAPI, Pydantic, Uvicorn
- **DB**: PostgreSQL 16
- **ORM/Migrations**: SQLAlchemy 2, Alembic
- **Fetch**: `httpx`, `tenacity`
- **Parsing**: `lxml`, `selectolax`, `pandas`, `readability-lxml`, `justext`
- **Browser fallback**: Playwright
- **Search**: Postgres FTS, optional pgvector
- **Monitoring**: Prometheus, Grafana, Loki
- **Packaging**: Docker
- **Orchestration**: Docker Compose for dev, Kubernetes for prod only if you need HA
- **Infra**: Terraform

A simple Docker topology:

```yaml
services:
  api:
    image: tracker-api:latest
  scheduler:
    image: tracker-api:latest
    command: ["python", "-m", "tracker.scheduler"]
  worker:
    image: tracker-api:latest
    deploy:
      replicas: 4
  browser:
    image: mcr.microsoft.com/playwright/python:v1
  postgres:
    image: postgres:16
  prometheus:
    image: prom/prometheus
  grafana:
    image: grafana/grafana
```

Useful Prometheus metrics:

- `fetch_attempts_total{mode,domain,status}`
- `conditional_head_hits_total`
- `browser_fallback_total`
- `parse_failures_total{parser_type}`
- `facts_published_total{fact_type,status}`
- `fact_conflicts_open`
- `source_staleness_seconds`
- `shadowai_sync_lag_seconds`

### Cost and scaling estimates

With 1,000 monitored URLs, no external LLM APIs, and conditional fetching, costs are modest.

Under the following assumptions:

- 80% of sources unchanged on a typical day,
- 200 full `GET` fetches/day,
- average compressed payload 300 KB,
- 50 browser fallbacks/day,
- one year of raw+normalized version retention in object storage,
- HA Postgres with moderate SSD,

you should expect roughly:

- **network egress/ingress**: low tens of GB/month,
- **object storage**: low hundreds of GB/year if you keep every version,
- **compute**: a small worker pool is enough,
- **monthly run-cost**: typically low hundreds of euros on a mainstream cloud, rising toward high hundreds if you add HA, persistent browser workers, and full observability stack.

The dominant operational cost is not compute. It is engineering time spent on parsers, source acceptance, and conflict resolution.

At 500 providers and roughly 1,000 URLs, a sensible steady-state might be:

- 1 scheduler,
- 4 HTTP workers,
- 1–2 browser workers,
- 1 Postgres primary plus backup,
- 1 object-store bucket,
- 1 ShadowAI sync consumer.

Throughput is not the bottleneck. **Authority resolution** is.

### EU-specific compliance posture

Designing the tracker to support European customers means documenting more than region labels. GDPR requires clarity on controller/processor roles, purpose limitation, security, processor arrangements, and third-country transfer issues. The AI Act adds governance obligations with a staged timeline and special relevance for GPAI and certain use categories. In Norway, the KI-forordningen is being implemented through the KI-loven framework, and Nkom has been positioned centrally in enforcement and guidance; at the same time, workplace monitoring and control-measure constraints under the Working Environment Act remain highly relevant for ShadowAI’s deployment model. ([eur-lex.europa.eu](https://eur-lex.europa.eu/eli/reg/2016/679/oj?utm_source=chatgpt.com))

That means the tracker should surface, and ShadowAI should store, fields such as:

- `dpa_available`
- `processor_or_controller_posture`
- `eu_or_eea_processing_claim`
- `non_customer_system_data_out_of_region`
- `subprocessors_outside_eea`
- `zero_data_retention_availability`
- `customer_managed_keys`
- `gpaimodel_provider_relation`
- `ai_act_notes`

This is especially important because official provider docs often include caveats. OpenAI says data residency does not apply to system data and requires certain conditions for non-US regions; Anthropic distinguishes product classes and states that commercial customer data is not used to train generative models by default; Google documents zero-data-retention and endpoint-boundary controls; Azure and AWS document routing behaviors that differ materially by deployment type. ([platform.openai.com](https://platform.openai.com/docs/models/default-usage-policies-by-endpoint?utm_source=chatgpt.com))

### Prioritized roadmap

The roadmap below assumes a small product engineering group. Effort is approximate person-weeks.

| Milestone | Owner | Scope | Effort |
|---|---|---|---:|
| Source authority foundation | Backend + data engineer | Authority-ranked source model, legal-entity schema, evidence links, source acceptance rules | 4 |
| Registry integrations | Backend engineer | GLEIF API + delta ingest, BRReg adapter, VIES validation, BRIS/national adapter abstraction | 4 |
| Deterministic parser framework | Backend engineer | Rule bundles, table parsers, XPath capture, negation/self-anchor logic, parser health checks | 5 |
| Temporal fact store | Backend engineer | Fact/fact_version/evidence/conflict schema, current-state materialized views | 3 |
| Scheduler and SLO enforcement | Platform engineer | Job leases, per-domain concurrency, stale-source incidents, metrics | 3 |
| Browser fallback and fetch hardening | Platform engineer | Playwright fallback, shell detection, retry/backoff, allow-lists | 2 |
| QA and golden corpus | QA + backend | Golden pages, regression tests, false-positive library, parser contracts | 4 |
| REST/webhooks and event signing | Backend engineer | Signed change events, idempotent delivery, replay endpoints | 2 |
| ShadowAI read-model integration | Backend + frontend | Change ingestion, vendor-risk joins, alerts, profile cards, timelines | 4 |
| Accessibility and municipal UX hardening | Frontend engineer | Tenant-facing evidence views, timeline UI, WCAG verification | 2 |
| Kubernetes/Terraform productionization | Platform engineer | HA Postgres, objects, secrets, monitoring, backup/restore, CI/CD | 3 |
| Conflict-review console | Product/backend | Human-only conflict workflow, audit logging, resolution policies | 2 |

A sensible implementation sequence is:

```mermaid
flowchart LR
    A[Authority + Registries] --> B[Parser Framework]
    B --> C[Temporal Fact Store]
    C --> D[Scheduler + SLOs]
    D --> E[Events + ShadowAI Sync]
    E --> F[UI + Review Console]
    F --> G[Prod Hardening]
```

The order matters. If you build UI, alerts, or customer-facing scoring before authority-ranked sources and temporal facts, you will simply accelerate incorrect conclusions.

### Final technical recommendation

Build the tracker as a **deterministic sovereignty graph**, not as a scraper, and not as a score engine. Make registry-backed legal-entity resolution and source authority the foundation. Use conditional fetching, strict parsers, paragraph-level evidence, temporal facts, and signed change events. Keep the control-plane internal and let ShadowAI consume only typed, evidence-backed changes. That path best fits your current system, your “LLM-free” requirement, the complexity of modern provider residency semantics, and the compliance expectations of Norwegian and EU customers. fileciteturn0file0