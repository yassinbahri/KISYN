# AI Provider Data Residency & Compliance Tracker
## Complete Technical Architecture and Implementation Specification

**Document status:** Build-ready architecture baseline  
**Version:** 1.0  
**Snapshot date:** 2026-07-27  
**Primary implementation language:** Python  
**Reference application framework:** Django + Django REST Framework  
**Primary database:** PostgreSQL  
**Queue and scheduler:** Celery + Redis, with a migration path to Temporal if workflow complexity requires it  
**Raw evidence storage:** S3-compatible object storage  
**Audience:** Founders, CTOs, backend engineers, data engineers, platform engineers, security engineers, compliance analysts, and product engineers

---

## 1. Purpose

This document specifies a production-grade platform that continuously tracks the data residency, processing location, retention, training-use policies, security controls, certifications, deployment options, and related compliance characteristics of major AI providers.

The system is not a generic web scraper. It is an evidence-backed, temporally versioned compliance intelligence platform.

Its core promise is:

> For every published fact, show the exact product scope, deployment mode, geography, effective time, authoritative source, captured evidence, confidence, freshness, and change history.

The platform must answer questions such as:

- Which AI APIs can process inference strictly within the European Union?
- Which providers support storage at rest in Norway, the EU, the United States, Canada, Japan, or another jurisdiction?
- Does a residency statement apply to the direct API, a chat product, an enterprise workspace, Azure, AWS Bedrock, Google Cloud, a private VPC deployment, or an on-premises deployment?
- Are prompts retained, and for how long?
- Can abuse-monitoring retention be disabled?
- Is customer content used for model training by default?
- Does regional failover remain inside the selected legal boundary?
- Which models and endpoints support a residency feature?
- What changed since yesterday, last month, or a specific contract review?
- What evidence supports each answer?
- Is the evidence still fresh?
- Is a claim official, contractual, inferred, or disputed?

---

## 2. Product Principles

### 2.1 Evidence before assertion

A fact without evidence is not a publishable fact. Every current value must point to one or more evidence records containing:

- source URL;
- provider;
- product and deployment scope;
- capture timestamp;
- content hash;
- exact supporting excerpt;
- source title;
- document version;
- location in the source;
- extraction method;
- verification status.

### 2.2 Product-level granularity

“OpenAI,” “Google,” or “Anthropic” is too broad. Residency properties must be attached to a precise offering.

Examples of distinct products that must not be merged:

- OpenAI API Platform;
- ChatGPT Enterprise;
- ChatGPT Edu;
- Azure OpenAI regional deployment;
- Azure OpenAI Data Zone deployment;
- Azure OpenAI Global deployment;
- Anthropic first-party Claude API;
- Claude through Amazon Bedrock;
- Claude through Google Cloud;
- Gemini Developer API;
- Gemini models through Google Cloud;
- Gemini Enterprise Agent Platform;
- Mistral hosted API;
- Mistral US endpoint;
- Mistral private or on-premises deployment;
- Cohere SaaS API;
- Cohere Model Vault;
- Cohere private VPC deployment;
- self-hosted open-weight models.

### 2.3 Separate storage, processing, routing, and support access

The following are separate fields:

- data stored at rest;
- model inference processing;
- temporary processing;
- cache location;
- telemetry and operational logs;
- abuse-monitoring data;
- control-plane metadata;
- backup location;
- failover routing;
- support personnel access;
- subprocessor location;
- training or fine-tuning use.

A provider saying “data is stored in Europe” does not necessarily mean inference is processed only in Europe.

### 2.4 Temporal truth

Provider policies change. Facts must be modeled as intervals:

- `valid_from`;
- `valid_to`;
- `observed_at`;
- `published_at`, when available;
- `effective_at`, when stated;
- `superseded_by`.

Never overwrite a historical fact.

### 2.5 Freshness is measurable

The UI must not merely show “updated today.” It must show:

- last successful check;
- last content change;
- expected check frequency;
- source status;
- current freshness state;
- stale reason;
- next scheduled check.

### 2.6 LLMs propose; deterministic systems decide

LLMs may extract candidate facts. They must not silently publish data.

Publication requires:

1. schema validation;
2. evidence-span validation;
3. source-scope validation;
4. temporal reconciliation;
5. conflict resolution;
6. confidence policy;
7. human review for sensitive or ambiguous changes.

### 2.7 Official sources dominate

The source hierarchy is:

1. contractual terms, service-specific terms, DPAs, official data residency commitments;
2. official product documentation;
3. official trust centers and subprocessor lists;
4. official release notes and changelogs;
5. official cloud APIs, CLIs, SDK specifications, and region listings;
6. official engineering or product blog posts;
7. official support articles;
8. official staff answers in support forums;
9. reputable secondary reporting;
10. community discussions.

Lower-tier sources can create review tasks but should not automatically override a higher-tier source.

---

## 3. Scope

### 3.1 In scope

- public web documentation;
- legal terms and archived legal terms;
- trust centers;
- compliance certificates and certificate metadata;
- subprocessor lists;
- product release notes;
- status pages;
- RSS and Atom feeds;
- sitemaps;
- provider APIs;
- cloud region and model availability APIs;
- public GitHub repositories and release feeds;
- Terraform provider schemas;
- SDK constants and endpoint registries;
- PDF documents;
- structured tables;
- historical document versions;
- extracted compliance facts;
- confidence and conflict tracking;
- alerts;
- public and authenticated APIs;
- enterprise reports.

### 3.2 Out of scope for the first release

- giving legal advice;
- claiming that a product is legally compliant for a customer merely because technical controls exist;
- automated acceptance of private contractual commitments that are not available to the system;
- bypassing authentication, CAPTCHAs, paywalls, or access controls;
- scraping prohibited sources in violation of terms;
- monitoring consumer social media as an authoritative source;
- monitoring every individual model benchmark;
- replacing security questionnaires or legal review.

### 3.3 Legal disclaimer behavior

The product must distinguish:

- **technical capability**: a documented feature exists;
- **provider commitment**: an official statement or contract says the provider commits to it;
- **certification**: a certification exists for a stated scope;
- **customer configuration requirement**: the customer must configure the service correctly;
- **legal conclusion**: outside the platform’s scope unless supplied by qualified counsel.

---

## 4. Definitions and Ontology

### 4.1 Core entities

| Entity | Definition |
|---|---|
| Provider | Commercial or organizational entity offering an AI service |
| Product | A separately marketed or contracted service |
| Offering | A product available through a particular hosting or commercial channel |
| Model | A named model or model family |
| Model version | A specific release, snapshot, or version |
| Deployment mode | Regional, data-zone, global, private VPC, on-premises, dedicated, shared SaaS, etc. |
| Endpoint | A network endpoint or logical API endpoint |
| Geography | A legal or commercial boundary such as EU, US, APAC |
| Cloud region | A named infrastructure region such as `europe-west4` |
| Jurisdiction | Legal territory such as Norway, EU/EEA, United States |
| Source | A monitored document, API, feed, repository, or endpoint |
| Document version | Immutable snapshot of retrieved source content |
| Evidence | Exact source material supporting or contradicting a fact |
| Fact | A normalized assertion with scope, value, and temporal validity |
| Observation | A crawler or API result at a point in time |
| Change | Difference between two observations or fact states |
| Review case | Human verification task |
| Publication | Approved current fact exposed through public interfaces |

### 4.2 Residency dimensions

The platform should use explicit dimensions instead of a single boolean:

```text
storage_at_rest_location
inference_processing_location
training_processing_location
fine_tuning_processing_location
temporary_file_location
cache_location
abuse_monitoring_location
telemetry_location
backup_location
disaster_recovery_location
support_access_location
control_plane_location
subprocessor_processing_location
```

### 4.3 Residency boundary types

```text
single_region
single_country
multi_region
legal_geography
provider_defined_data_zone
global
customer_infrastructure
not_documented
not_applicable
```

### 4.4 Fact status

```text
candidate
verified
published
disputed
superseded
withdrawn
not_applicable
unknown
```

### 4.5 Value semantics

Do not use arbitrary strings for core fields. Use typed values.

Examples:

```json
{
  "fact_type": "inference_processing_location",
  "value": {
    "boundary_type": "legal_geography",
    "boundary_code": "EU",
    "included_locations": [],
    "excluded_locations": ["GB", "CH"],
    "customer_selectable": true,
    "fallback_allowed": true,
    "fallback_boundary": "EU"
  }
}
```

```json
{
  "fact_type": "customer_content_training",
  "value": {
    "used_for_training": false,
    "default": true,
    "opt_out_available": null,
    "exceptions": ["explicit customer instruction"]
  }
}
```

```json
{
  "fact_type": "request_retention",
  "value": {
    "duration_seconds": 0,
    "retention_class": "zero_data_retention",
    "conditions": ["approved enterprise configuration"],
    "excluded_features": ["feature-specific logging may apply"]
  }
}
```

---

## 5. Functional Requirements

### 5.1 Provider management

The system must allow authorized operators to:

- create a provider;
- define legal names and aliases;
- define products and offerings;
- set provider priority;
- assign source adapters;
- enable or disable monitoring;
- define source-level SLAs;
- mark a provider as deprecated or acquired;
- record provider ownership changes.

### 5.2 Source management

For every source, operators must be able to configure:

- URL or API identifier;
- source type;
- authority level;
- product scope;
- expected content type;
- fetch method;
- authentication mechanism;
- refresh frequency;
- time zone;
- locale;
- parser;
- adapter;
- legal restrictions;
- robots-policy decision;
- retention policy;
- alert severity;
- known dynamic sections to ignore;
- canonical URL;
- archived versions;
- manual verification notes.

### 5.3 Daily freshness

Every Tier-1 source must be successfully checked at least once per rolling 24-hour period.

A “check” means one of:

- a successful conditional HTTP validation;
- a successful full fetch;
- a successful structured API query;
- a successful feed poll;
- a successful repository release/tag query.

A failed request does not count as fresh.

### 5.4 Change detection

The system must detect:

- full-document changes;
- section-level changes;
- table row additions or removals;
- value changes;
- link changes;
- newly discovered documents;
- deleted documents;
- redirects;
- changed legal effective dates;
- PDF replacement;
- model and region matrix changes;
- subprocessor additions and removals.

### 5.5 Fact extraction

The system must extract at least:

- provider;
- product;
- offering channel;
- deployment mode;
- model applicability;
- geography;
- storage location;
- processing location;
- retention;
- training use;
- abuse monitoring;
- encryption;
- customer-managed keys;
- private networking;
- subprocessors;
- certifications;
- contractual documents;
- availability status;
- eligibility conditions;
- pricing modifiers when directly relevant to residency;
- effective date;
- evidence.

### 5.6 Historical queries

The API must support:

- current state;
- state as of a date;
- changes within a date range;
- first observed date;
- first published date;
- source-document timeline;
- fact timeline;
- conflict history.

### 5.7 Review workflow

Reviewers must be able to:

- inspect before-and-after source content;
- inspect extraction candidates;
- inspect exact evidence;
- approve;
- reject;
- modify normalized scope;
- split a candidate into multiple facts;
- merge duplicates;
- mark a conflict;
- request re-crawl;
- suppress known noise;
- add an official private source where permitted;
- record a rationale.

### 5.8 Alerts

Alerts must support:

- email;
- Slack;
- Microsoft Teams;
- webhook;
- in-app notifications.

Rules must filter by:

- provider;
- product;
- geography;
- fact type;
- severity;
- model;
- source authority;
- confidence;
- change type.

---

## 6. Non-Functional Requirements

### 6.1 Availability

Initial target:

- public read API: 99.9%;
- authenticated dashboard: 99.9%;
- crawler pipeline: 99.5%;
- ingestion may be eventually consistent;
- published facts must remain available during crawler outages.

### 6.2 Freshness SLO

| Source tier | Target polling | Maximum healthy age |
|---|---:|---:|
| Critical legal/residency page | 6 hours | 24 hours |
| Region/model matrix | 6 hours | 24 hours |
| Release notes/RSS | 1 hour | 6 hours |
| Trust center/subprocessors | 12 hours | 24 hours |
| General security documentation | 24 hours | 48 hours |
| Low-priority background documentation | 72 hours | 7 days |

### 6.3 Performance

- current provider page: p95 under 500 ms from cache;
- comparison query: p95 under 1.5 seconds;
- change feed: p95 under 800 ms;
- evidence document retrieval: p95 under 2 seconds;
- asynchronous report generation: under 60 seconds for normal reports.

### 6.4 Scale assumptions

Initial:

- 30 providers;
- 150 products and offerings;
- 2,000 monitored sources;
- 10,000 fetch observations per day;
- 50–300 changed source versions per day;
- 1–10 million facts/evidence rows over several years.

Growth target:

- 250 providers;
- 25,000 sources;
- 250,000 checks per day;
- 100 million historical rows.

### 6.5 Security

- encryption in transit and at rest;
- least-privilege IAM;
- tenant isolation;
- auditable reviewer changes;
- secret rotation;
- signed webhooks;
- no arbitrary code execution in crawler workers;
- sandboxed browser rendering;
- malware scanning for downloaded documents;
- egress restrictions;
- dependency scanning;
- artifact integrity hashes.

### 6.6 Data durability

- PostgreSQL point-in-time recovery;
- versioned object storage;
- immutable evidence bucket or object lock for high-assurance tiers;
- cross-region backups where legally acceptable;
- tested restore procedures.

---

## 7. High-Level Architecture

```mermaid
flowchart LR
    A[Source Registry] --> B[Scheduler]
    B --> C[Job Queue]
    C --> D[HTTP Fetch Workers]
    C --> E[Browser Workers]
    C --> F[API and Feed Workers]
    D --> G[Raw Object Storage]
    E --> G
    F --> G
    D --> H[Normalizer]
    E --> H
    F --> H
    H --> I[Structural and Semantic Diff]
    I --> J{Meaningful change?}
    J -- No --> K[Freshness Observation]
    J -- Yes --> L[Candidate Extraction]
    L --> M[Validation and Reconciliation]
    M --> N{Auto-publish allowed?}
    N -- Yes --> O[Temporal Fact Store]
    N -- No --> P[Human Review Queue]
    P --> O
    O --> Q[Read Models and Search Index]
    Q --> R[REST API]
    Q --> S[Dashboard]
    O --> T[Alert Engine]
    O --> U[Report Generator]
```

### 7.1 Recommended deployment shape

Start as a modular monolith plus worker processes:

- Django application;
- PostgreSQL;
- Redis;
- Celery worker pools;
- browser worker pool;
- S3-compatible storage;
- a separate Next.js or Nuxt frontend, or Django templates for a faster MVP.

Do not begin with many microservices. Preserve service boundaries in code and event contracts so components can be extracted later.

### 7.2 Process groups

```text
web
api
scheduler
fetch-http
fetch-browser
fetch-structured
normalize
extract
validate
review
alerts
reports
maintenance
```

Each process group can initially share the same codebase and container image, with different commands and autoscaling rules.

---

## 8. Repository Structure

```text
ai-residency-tracker/
├── README.md
├── pyproject.toml
├── uv.lock
├── manage.py
├── docker-compose.yml
├── Makefile
├── .env.example
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── local.py
│   │   ├── test.py
│   │   └── production.py
│   ├── urls.py
│   ├── celery.py
│   └── logging.py
├── apps/
│   ├── accounts/
│   ├── providers/
│   ├── catalog/
│   ├── sources/
│   ├── ingestion/
│   ├── documents/
│   ├── extraction/
│   ├── facts/
│   ├── review/
│   ├── alerts/
│   ├── search/
│   ├── reports/
│   ├── api/
│   └── audit/
├── adapters/
│   ├── base/
│   ├── openai/
│   ├── anthropic/
│   ├── azure_foundry/
│   ├── aws_bedrock/
│   ├── google_cloud/
│   ├── google_gemini_api/
│   ├── mistral/
│   ├── cohere/
│   └── generic/
├── pipelines/
│   ├── fetch.py
│   ├── normalize.py
│   ├── diff.py
│   ├── extract.py
│   ├── validate.py
│   └── publish.py
├── contracts/
│   ├── events/
│   ├── extraction/
│   └── openapi/
├── prompts/
│   ├── residency_extraction.md
│   ├── retention_extraction.md
│   ├── conflict_resolution.md
│   └── source_scope.md
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── contract/
│   ├── adapters/
│   ├── fixtures/
│   └── e2e/
├── infra/
│   ├── terraform/
│   ├── kubernetes/
│   ├── helm/
│   └── monitoring/
├── scripts/
│   ├── seed_sources.py
│   ├── backfill.py
│   ├── verify_freshness.py
│   └── export_snapshot.py
└── docs/
    ├── architecture.md
    ├── adapter-sdk.md
    ├── runbooks/
    └── decisions/
```

---

## 9. Source Registry

The source registry is the control plane for ingestion.

### 9.1 Source types

```text
html_document
javascript_document
pdf
rss
atom
sitemap
robots
json_api
xml_api
graphql_api
cloud_region_api
github_release
github_file
git_repository
terraform_schema
status_page
trust_center
legal_document
manual_document
```

### 9.2 Authority levels

```text
contractual
official_legal
official_product_documentation
official_trust_center
official_release_notes
official_api
official_blog
official_support
official_forum_staff
secondary_reputable
community
```

### 9.3 Source configuration example

```yaml
provider: openai
product: api_platform
source_key: openai-api-data-controls
url: https://developers.openai.com/api/docs/guides/your-data
source_type: html_document
authority: official_product_documentation
priority: critical
poll_interval: 6h
max_healthy_age: 24h
fetch_strategy:
  method: conditional_get
  browser_fallback: true
normalization:
  content_selector: main
  remove_selectors:
    - nav
    - footer
    - script
    - style
  preserve_tables: true
  preserve_links: true
extraction_profiles:
  - data_residency
  - retention
  - training_use
scope:
  product: api_platform
  deployment_modes:
    - direct_api
```

### 9.4 Discovery sources

Use:

- provider sitemaps;
- documentation navigation trees;
- RSS/Atom feeds;
- official changelog indexes;
- GitHub organization repositories;
- trust-center indexes;
- legal-center indexes;
- cloud service model catalogs;
- HTML links from existing authoritative pages.

Newly discovered URLs enter `candidate` state. They are not automatically treated as authoritative until classified.

---

## 10. Scheduling and Freshness

### 10.1 Scheduling algorithm

Every source has:

- `poll_interval_seconds`;
- `next_check_at`;
- `max_healthy_age_seconds`;
- `priority`;
- `failure_count`;
- `backoff_until`;
- `jitter_window_seconds`.

Scheduler query:

```sql
SELECT id
FROM source
WHERE enabled = TRUE
  AND next_check_at <= NOW()
  AND (backoff_until IS NULL OR backoff_until <= NOW())
ORDER BY priority DESC, next_check_at ASC
FOR UPDATE SKIP LOCKED
LIMIT 1000;
```

### 10.2 Check cadence

Do not run one giant midnight batch. Spread checks across the day with deterministic jitter.

Benefits:

- avoids load spikes;
- reduces provider rate-limit risk;
- provides better time-to-detection;
- reduces synchronized retries;
- lets the system recover before the daily SLO is breached.

### 10.3 Freshness state machine

```text
fresh
due
checking
degraded
stale
blocked
disabled
```

Rules:

- `fresh`: successful check within max healthy age;
- `due`: next check time passed;
- `checking`: active leased job;
- `degraded`: repeated failures but still within max healthy age;
- `stale`: no successful check within max healthy age;
- `blocked`: authentication, robots, or access issue requires action;
- `disabled`: intentionally not monitored.

### 10.4 Retry policy

Use capped exponential backoff with jitter:

```python
delay = min(base_seconds * (2 ** attempt), max_seconds)
delay += random.uniform(0, jitter_seconds)
```

Suggested:

- network timeout: retry 3 times within job;
- HTTP 429: honor `Retry-After`;
- HTTP 500–599: retry;
- HTTP 401/403: mark blocked after a small number of retries;
- parse error: save raw document and create a parser incident;
- browser crash: retry on a clean browser context;
- content too large: stream to object storage and process asynchronously.

### 10.5 Daily freshness proof

Run a daily audit at 06:00 Europe/Oslo:

```sql
SELECT s.id, s.canonical_url, s.max_healthy_age_seconds, s.last_success_at
FROM source s
WHERE s.enabled = TRUE
  AND (
    s.last_success_at IS NULL OR
    s.last_success_at < NOW() - make_interval(secs => s.max_healthy_age_seconds)
  );
```

The audit:

- creates an incident;
- notifies operations;
- raises the source’s queue priority;
- attempts alternate fetch routes;
- marks affected published facts with a freshness warning if the breach persists.

---

## 11. Fetching Layer

### 11.1 Fetch strategy order

1. conditional HTTP GET;
2. ordinary HTTP GET;
3. provider API;
4. feed;
5. browser rendering;
6. archival fallback;
7. manual review.

Avoid relying on `HEAD`; many sites implement it incorrectly. Prefer conditional GET with:

- `If-None-Match`;
- `If-Modified-Since`.

### 11.2 HTTP client requirements

- asynchronous connection pooling;
- DNS caching;
- HTTP/2 where reliable;
- per-domain concurrency limits;
- per-domain rate limits;
- configurable timeouts;
- redirect tracking;
- TLS verification;
- compressed responses;
- content-length safeguards;
- maximum redirect count;
- retry classification;
- user-agent identification;
- request ID propagation.

### 11.3 Example fetcher

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, UTC
from hashlib import sha256
from typing import Mapping

import httpx


@dataclass(frozen=True)
class FetchRequest:
    source_id: str
    url: str
    etag: str | None = None
    last_modified: str | None = None


@dataclass(frozen=True)
class FetchResult:
    source_id: str
    url: str
    status_code: int
    fetched_at: datetime
    headers: Mapping[str, str]
    body: bytes | None
    body_sha256: str | None
    not_modified: bool


class HttpFetcher:
    def __init__(self, timeout_seconds: float = 30.0) -> None:
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout_seconds),
            follow_redirects=True,
            headers={
                "User-Agent": (
                    "AIResidencyTracker/1.0 "
                    "(compliance documentation monitor; contact=ops@example.com)"
                )
            },
        )

    async def fetch(self, request: FetchRequest) -> FetchResult:
        headers: dict[str, str] = {}
        if request.etag:
            headers["If-None-Match"] = request.etag
        if request.last_modified:
            headers["If-Modified-Since"] = request.last_modified

        response = await self.client.get(request.url, headers=headers)

        if response.status_code == 304:
            return FetchResult(
                source_id=request.source_id,
                url=str(response.url),
                status_code=304,
                fetched_at=datetime.now(UTC),
                headers=dict(response.headers),
                body=None,
                body_sha256=None,
                not_modified=True,
            )

        response.raise_for_status()
        body = response.content

        return FetchResult(
            source_id=request.source_id,
            url=str(response.url),
            status_code=response.status_code,
            fetched_at=datetime.now(UTC),
            headers=dict(response.headers),
            body=body,
            body_sha256=sha256(body).hexdigest(),
            not_modified=False,
        )
```

### 11.4 Browser worker isolation

Browser workers should be separate from ordinary fetch workers.

Requirements:

- ephemeral browser context per source;
- JavaScript enabled only when required;
- downloads disabled unless expected;
- service workers disabled where possible;
- block images, fonts, video, advertising, and analytics;
- request allowlist;
- private-network access disabled;
- no cloud metadata access;
- seccomp/AppArmor profile;
- read-only root filesystem;
- low CPU and memory limits;
- navigation timeout;
- script timeout;
- screenshot on parsing failure;
- DOM snapshot and final HTML saved.

### 11.5 Robots and terms policy

Maintain a decision record for each domain:

- robots.txt result;
- terms review status;
- permitted fetch frequency;
- named contact;
- manual exception;
- last policy review date.

The crawler must not bypass authentication, bot protections, or access restrictions.

---

## 12. Raw Evidence Storage

### 12.1 Object storage layout

```text
s3://evidence/
  provider={provider_slug}/
    source={source_uuid}/
      year=2026/month=07/day=27/
        observation={observation_uuid}/
          response-body.bin
          response-headers.json
          request.json
          normalized.md
          normalized.json
          screenshot.png
          diff.json
          metadata.json
```

### 12.2 Immutability

Once referenced by published evidence:

- do not modify;
- content-address with SHA-256;
- enable bucket versioning;
- consider object lock for contractual evidence;
- log all reads of restricted evidence.

### 12.3 Deduplication

Store objects by content hash and maintain logical references:

```text
blob/{sha256[0:2]}/{sha256}
```

This prevents duplicate storage when pages are unchanged across many checks.

---

## 13. Content Normalization

### 13.1 Goals

Normalization must:

- preserve semantic meaning;
- remove irrelevant layout noise;
- maintain headings and hierarchy;
- preserve tables as structured rows;
- preserve links;
- preserve lists;
- retain source anchors or stable locators;
- support deterministic reprocessing.

### 13.2 Output model

```json
{
  "title": "Data controls in the OpenAI platform",
  "language": "en",
  "sections": [
    {
      "section_id": "sha256:...",
      "heading_path": ["Data residency", "Regional endpoints"],
      "ordinal": 14,
      "text": "...",
      "links": [],
      "tables": [],
      "source_locator": {
        "css": "main h2:nth-of-type(3) + div",
        "dom_path": "...",
        "page": null
      }
    }
  ]
}
```

### 13.3 Stable section IDs

A stable section ID should combine:

- normalized heading path;
- semantic fingerprint;
- nearest stable anchor.

Do not use only an ordinal because content inserted above a section changes ordinals.

### 13.4 Boilerplate filtering

Use a layered process:

1. provider-specific selectors;
2. generic readability extraction;
3. DOM-density filtering;
4. repeated-template detection across pages;
5. manual suppression rules.

### 13.5 PDF handling

For PDFs:

- preserve original PDF;
- extract embedded text;
- preserve page numbers;
- render pages for visual review;
- extract tables separately;
- record whether text came from embedded text or OCR;
- never treat OCR as equal confidence to native text without validation;
- compare PDFs by page object hashes and normalized text.

### 13.6 Structured table representation

```json
{
  "caption": "Regional availability",
  "headers": ["Model", "EU", "US", "Global"],
  "rows": [
    ["model-a", "Yes", "Yes", "Yes"],
    ["model-b", "No", "Yes", "Yes"]
  ],
  "source_locator": {"table_index": 2}
}
```

Tables should be diffed by key columns where possible.

---

## 14. Change Detection

### 14.1 Layers

Use four change layers:

1. transport change;
2. content change;
3. structural change;
4. semantic fact change.

### 14.2 Transport change

Compare:

- ETag;
- Last-Modified;
- HTTP status;
- final URL;
- headers;
- raw body hash.

### 14.3 Content change

Compare canonical normalized content hash.

Canonicalization should remove:

- volatile timestamps unrelated to policy;
- randomized element IDs;
- tracking parameters;
- session tokens;
- navigation counts;
- cookie banners;
- “last viewed” UI;
- dynamic search widgets.

### 14.4 Structural diff

Produce:

- added sections;
- removed sections;
- modified sections;
- moved sections;
- table row additions;
- table row removals;
- changed cells;
- changed links.

### 14.5 Semantic diff

A semantic classifier decides whether a structural change is relevant to tracked facts.

Categories:

```text
residency
retention
training
model_availability
region_availability
security
certification
subprocessor
legal_terms
pricing
editorial
navigation
unknown
```

### 14.6 Do not skip periodic re-extraction

Even if content does not change, run a full re-extraction periodically, for example every 90 days, after:

- extraction schema changes;
- prompt changes;
- ontology changes;
- parser upgrades;
- model upgrades.

This catches earlier extraction mistakes.

---

## 15. Extraction Architecture

### 15.1 Extraction stages

```text
scope classification
→ candidate passage selection
→ deterministic parsing
→ LLM structured extraction
→ evidence alignment
→ rule validation
→ cross-source reconciliation
→ publication decision
```

### 15.2 Scope classification

Before extracting a fact, identify:

- provider;
- product;
- direct or third-party distribution;
- deployment type;
- model scope;
- customer tier;
- geography;
- whether the statement is default, optional, or conditional;
- whether it refers to storage, processing, logs, or another dimension.

### 15.3 Deterministic extractors

Use deterministic parsers first for:

- region tables;
- model matrices;
- ISO country lists;
- retention durations;
- dates;
- certificate names;
- endpoint hostnames;
- JSON and XML APIs;
- SDK enums;
- Terraform schemas.

### 15.4 LLM extraction

LLMs are best for:

- policy prose;
- conditions and exceptions;
- ambiguous product scope;
- cross-paragraph relationships;
- legal-document summaries;
- evidence selection.

### 15.5 Extraction JSON schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ComplianceFactCandidate",
  "type": "object",
  "required": [
    "fact_type",
    "subject",
    "value",
    "evidence",
    "confidence"
  ],
  "properties": {
    "fact_type": {
      "type": "string",
      "enum": [
        "storage_at_rest_location",
        "inference_processing_location",
        "request_retention",
        "abuse_monitoring_retention",
        "customer_content_training",
        "customer_managed_keys",
        "private_networking",
        "certification",
        "subprocessor",
        "model_region_availability"
      ]
    },
    "subject": {
      "type": "object",
      "required": ["provider", "product"],
      "properties": {
        "provider": {"type": "string"},
        "product": {"type": "string"},
        "offering": {"type": ["string", "null"]},
        "deployment_mode": {"type": ["string", "null"]},
        "models": {
          "type": "array",
          "items": {"type": "string"}
        },
        "customer_tier": {"type": ["string", "null"]}
      }
    },
    "value": {"type": "object"},
    "conditions": {
      "type": "array",
      "items": {"type": "string"}
    },
    "exceptions": {
      "type": "array",
      "items": {"type": "string"}
    },
    "effective_date": {
      "type": ["string", "null"],
      "format": "date"
    },
    "evidence": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "required": ["quote", "section_id"],
        "properties": {
          "quote": {"type": "string"},
          "section_id": {"type": "string"},
          "start_char": {"type": ["integer", "null"]},
          "end_char": {"type": ["integer", "null"]}
        }
      }
    },
    "confidence": {
      "type": "number",
      "minimum": 0,
      "maximum": 1
    },
    "uncertainties": {
      "type": "array",
      "items": {"type": "string"}
    }
  }
}
```

### 15.6 Extraction prompt

```text
You extract compliance facts from official AI-provider documents.

Rules:
1. Use only the supplied document.
2. Do not infer a country, region, product, model, or deployment type that is not explicit.
3. Separate storage location from inference-processing location.
4. Separate direct-provider products from cloud-hosted versions.
5. Preserve conditions, eligibility restrictions, exceptions, and feature exclusions.
6. A statement about "availability in a country" is not automatically a residency guarantee.
7. A statement about "data at rest" is not automatically a processing-location guarantee.
8. Return no fact when the document is insufficient.
9. Every fact must include an exact evidence span.
10. Return JSON matching the supplied schema.
```

### 15.7 Evidence alignment

After LLM output:

- verify every quote occurs in the normalized document;
- verify character offsets;
- reject paraphrased evidence;
- ensure the evidence supports the typed field;
- enforce a maximum quote length;
- store surrounding context separately.

### 15.8 Model strategy

Use one strong extraction model initially. Cross-model validation should be selective, not universal.

Cross-validate when:

- source authority is contractual;
- a residency boundary changes;
- a previously supported region is removed;
- a provider starts or stops training on customer content;
- a zero-retention claim changes;
- two official sources conflict;
- confidence is below threshold.

---

## 16. Confidence and Publication Policy

### 16.1 Confidence components

```text
source_authority_score
scope_clarity_score
evidence_directness_score
parser_reliability_score
cross_source_agreement_score
temporal_clarity_score
extraction_model_score
review_score
```

Example weighted score:

```text
0.25 source authority
0.20 evidence directness
0.15 scope clarity
0.10 parser reliability
0.10 cross-source agreement
0.10 temporal clarity
0.10 extraction confidence
```

### 16.2 Auto-publication rules

A candidate may auto-publish only when:

- source authority is official documentation or stronger;
- evidence is exact;
- schema validates;
- scope maps to an existing product;
- no unresolved higher-authority conflict exists;
- confidence is at least 0.92;
- change is not classified as critical;
- the adapter has a proven precision history.

### 16.3 Mandatory human review

Require review for:

- legal terms;
- DPA changes;
- residency boundary reduction;
- a region being removed;
- training-use policy change;
- retention increase;
- zero-data-retention removal;
- newly discovered subprocessor;
- deleted authoritative source;
- cross-source disagreement;
- confidence below threshold;
- OCR-derived critical fact;
- first fact for a new provider or product.


---

## 17. Conflict Resolution

### 17.1 Conflict examples

- product documentation says EU processing, but legal terms say global;
- a blog announces a feature but current documentation does not list it;
- a region table lists a model, but deployment API does not;
- a trust-center certificate expired;
- direct API behavior differs from cloud-hosted behavior.

### 17.2 Resolution rules

1. never silently choose one;
2. create a conflict group;
3. rank by authority;
4. compare publication and effective dates;
5. compare product scope;
6. compare region and model scope;
7. publish a qualified fact only when supportable;
8. expose unresolved conflict to reviewers;
9. keep the prior published fact until explicitly superseded, but mark a freshness or conflict warning.

### 17.3 Conflict data model

```json
{
  "type": "source_disagreement",
  "fact_key": "provider/product/deployment/inference_processing_location",
  "claims": [
    {"source": "A", "value": "EU", "authority": "official_docs"},
    {"source": "B", "value": "global", "authority": "official_legal"}
  ],
  "status": "open",
  "severity": "critical"
}
```

---

## 18. Temporal Data Model

Use PostgreSQL as the system of record.

### 18.1 Main tables

- `provider`;
- `product`;
- `offering`;
- `model`;
- `deployment_mode`;
- `geography`;
- `source`;
- `source_observation`;
- `document_blob`;
- `document_version`;
- `document_section`;
- `extraction_run`;
- `fact_candidate`;
- `fact`;
- `fact_version`;
- `evidence`;
- `conflict`;
- `review_case`;
- `review_action`;
- `alert_rule`;
- `alert_event`;
- `audit_log`.

### 18.2 PostgreSQL extensions

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;
```

Use `vector` only if semantic retrieval is required. It is not necessary for the correctness path.

### 18.3 Core DDL

```sql
CREATE TYPE source_authority AS ENUM (
    'contractual',
    'official_legal',
    'official_product_documentation',
    'official_trust_center',
    'official_release_notes',
    'official_api',
    'official_blog',
    'official_support',
    'official_forum_staff',
    'secondary_reputable',
    'community'
);

CREATE TYPE fact_status AS ENUM (
    'candidate',
    'verified',
    'published',
    'disputed',
    'superseded',
    'withdrawn',
    'not_applicable',
    'unknown'
);

CREATE TABLE provider (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    slug text NOT NULL UNIQUE,
    legal_name text NOT NULL,
    display_name text NOT NULL,
    website_url text,
    status text NOT NULL DEFAULT 'active',
    priority smallint NOT NULL DEFAULT 50,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE product (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    provider_id uuid NOT NULL REFERENCES provider(id),
    slug text NOT NULL,
    display_name text NOT NULL,
    description text,
    product_type text NOT NULL,
    status text NOT NULL DEFAULT 'active',
    introduced_at date,
    retired_at date,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (provider_id, slug)
);

CREATE TABLE offering (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    product_id uuid NOT NULL REFERENCES product(id),
    slug text NOT NULL,
    display_name text NOT NULL,
    channel text NOT NULL,
    cloud_provider text,
    customer_managed boolean NOT NULL DEFAULT false,
    status text NOT NULL DEFAULT 'active',
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (product_id, slug)
);

CREATE TABLE geography (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code text NOT NULL UNIQUE,
    display_name text NOT NULL,
    boundary_type text NOT NULL,
    parent_id uuid REFERENCES geography(id),
    definition jsonb NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE source (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    provider_id uuid NOT NULL REFERENCES provider(id),
    product_id uuid REFERENCES product(id),
    offering_id uuid REFERENCES offering(id),
    source_key text NOT NULL,
    canonical_url text NOT NULL,
    source_type text NOT NULL,
    authority source_authority NOT NULL,
    priority smallint NOT NULL DEFAULT 50,
    enabled boolean NOT NULL DEFAULT true,
    poll_interval_seconds integer NOT NULL,
    max_healthy_age_seconds integer NOT NULL,
    adapter_key text NOT NULL,
    parser_config jsonb NOT NULL DEFAULT '{}'::jsonb,
    scope_config jsonb NOT NULL DEFAULT '{}'::jsonb,
    legal_review_status text NOT NULL DEFAULT 'pending',
    etag text,
    last_modified text,
    last_success_at timestamptz,
    last_change_at timestamptz,
    next_check_at timestamptz NOT NULL DEFAULT now(),
    failure_count integer NOT NULL DEFAULT 0,
    backoff_until timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (provider_id, source_key)
);

CREATE INDEX source_due_idx
ON source (next_check_at, priority DESC)
WHERE enabled = true;

CREATE TABLE source_observation (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id uuid NOT NULL REFERENCES source(id),
    checked_at timestamptz NOT NULL,
    completed_at timestamptz,
    status text NOT NULL,
    http_status integer,
    final_url text,
    etag text,
    last_modified text,
    content_length bigint,
    raw_sha256 text,
    normalized_sha256 text,
    response_headers jsonb NOT NULL DEFAULT '{}'::jsonb,
    error_class text,
    error_message text,
    duration_ms integer,
    worker_id text,
    trace_id text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX source_observation_source_time_idx
ON source_observation (source_id, checked_at DESC);

CREATE TABLE document_blob (
    sha256 text PRIMARY KEY,
    object_uri text NOT NULL,
    media_type text NOT NULL,
    size_bytes bigint NOT NULL,
    encryption_key_id text,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE document_version (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id uuid NOT NULL REFERENCES source(id),
    observation_id uuid NOT NULL REFERENCES source_observation(id),
    raw_blob_sha256 text REFERENCES document_blob(sha256),
    normalized_blob_sha256 text REFERENCES document_blob(sha256),
    normalized_sha256 text NOT NULL,
    title text,
    language text,
    published_at timestamptz,
    effective_at timestamptz,
    predecessor_id uuid REFERENCES document_version(id),
    is_meaningful_change boolean,
    change_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX document_version_source_hash_idx
ON document_version (source_id, normalized_sha256);

CREATE TABLE document_section (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_version_id uuid NOT NULL REFERENCES document_version(id) ON DELETE CASCADE,
    stable_key text NOT NULL,
    heading_path text[] NOT NULL DEFAULT '{}',
    ordinal integer NOT NULL,
    text_content text NOT NULL,
    text_sha256 text NOT NULL,
    structured_content jsonb NOT NULL DEFAULT '{}'::jsonb,
    source_locator jsonb NOT NULL DEFAULT '{}'::jsonb,
    UNIQUE (document_version_id, stable_key)
);

CREATE INDEX document_section_search_idx
ON document_section
USING gin (to_tsvector('simple', text_content));

CREATE TABLE extraction_run (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_version_id uuid NOT NULL REFERENCES document_version(id),
    extractor_version text NOT NULL,
    model_provider text,
    model_name text,
    prompt_version text,
    schema_version text NOT NULL,
    input_sha256 text NOT NULL,
    status text NOT NULL,
    token_usage jsonb NOT NULL DEFAULT '{}'::jsonb,
    cost_usd numeric(12,6),
    started_at timestamptz NOT NULL,
    completed_at timestamptz,
    error_message text
);

CREATE TABLE fact (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    fact_key text NOT NULL UNIQUE,
    provider_id uuid NOT NULL REFERENCES provider(id),
    product_id uuid NOT NULL REFERENCES product(id),
    offering_id uuid REFERENCES offering(id),
    fact_type text NOT NULL,
    subject_scope jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE fact_version (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    fact_id uuid NOT NULL REFERENCES fact(id),
    status fact_status NOT NULL,
    value jsonb NOT NULL,
    conditions jsonb NOT NULL DEFAULT '[]'::jsonb,
    exceptions jsonb NOT NULL DEFAULT '[]'::jsonb,
    confidence numeric(5,4) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    valid_range tstzrange NOT NULL,
    observed_at timestamptz NOT NULL,
    published_at timestamptz,
    extraction_run_id uuid REFERENCES extraction_run(id),
    supersedes_id uuid REFERENCES fact_version(id),
    created_by_type text NOT NULL,
    created_by_id text,
    created_at timestamptz NOT NULL DEFAULT now(),
    EXCLUDE USING gist (
        fact_id WITH =,
        valid_range WITH &&
    ) WHERE (status IN ('verified', 'published'))
);

CREATE INDEX fact_version_current_idx
ON fact_version (fact_id)
WHERE upper_inf(valid_range)
  AND status IN ('verified', 'published');

CREATE TABLE evidence (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    fact_version_id uuid NOT NULL REFERENCES fact_version(id) ON DELETE CASCADE,
    document_version_id uuid NOT NULL REFERENCES document_version(id),
    document_section_id uuid REFERENCES document_section(id),
    evidence_type text NOT NULL,
    exact_quote text NOT NULL,
    context_before text,
    context_after text,
    start_char integer,
    end_char integer,
    source_locator jsonb NOT NULL DEFAULT '{}'::jsonb,
    supports boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE review_case (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    case_type text NOT NULL,
    severity text NOT NULL,
    status text NOT NULL DEFAULT 'open',
    provider_id uuid REFERENCES provider(id),
    source_id uuid REFERENCES source(id),
    fact_id uuid REFERENCES fact(id),
    payload jsonb NOT NULL,
    assigned_to uuid,
    due_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    resolved_at timestamptz
);

CREATE INDEX review_case_queue_idx
ON review_case (status, severity, created_at)
WHERE status IN ('open', 'in_progress');

CREATE TABLE audit_log (
    id bigserial PRIMARY KEY,
    actor_type text NOT NULL,
    actor_id text,
    action text NOT NULL,
    entity_type text NOT NULL,
    entity_id text NOT NULL,
    before_state jsonb,
    after_state jsonb,
    request_id text,
    ip_address inet,
    created_at timestamptz NOT NULL DEFAULT now()
);
```

### 18.4 Fact key construction

A fact key must be deterministic:

```text
provider
/product
/offering
/fact_type
/deployment_mode
/model_scope_hash
/geography_scope_hash
/customer_tier
```

Normalize and hash arrays to avoid order differences.

### 18.5 Temporal update transaction

When publishing a changed fact:

1. lock the current fact row;
2. compare normalized values;
3. if identical, add evidence without opening a new version;
4. if changed, close the previous `valid_range`;
5. insert the new version;
6. create a change event;
7. commit;
8. emit an outbox event.

Use a transactional outbox.

---

## 19. Event Contracts

### 19.1 Event envelope

```json
{
  "event_id": "uuid",
  "event_type": "source.changed.v1",
  "occurred_at": "2026-07-27T10:15:00Z",
  "producer": "ingestion",
  "trace_id": "uuid",
  "subject": "source/uuid",
  "data": {}
}
```

### 19.2 Important events

```text
source.check.requested.v1
source.checked.v1
source.check_failed.v1
source.changed.v1
document.normalized.v1
document.diffed.v1
extraction.requested.v1
extraction.completed.v1
fact.candidate_created.v1
fact.review_required.v1
fact.published.v1
fact.superseded.v1
freshness.breached.v1
alert.requested.v1
```

### 19.3 Transactional outbox

```sql
CREATE TABLE outbox_event (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    topic text NOT NULL,
    key text NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    published_at timestamptz,
    attempts integer NOT NULL DEFAULT 0
);

CREATE INDEX outbox_unpublished_idx
ON outbox_event (created_at)
WHERE published_at IS NULL;
```

---

## 20. Provider Adapter SDK

### 20.1 Interface

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Iterable


@dataclass(frozen=True)
class DiscoveredSource:
    source_key: str
    url: str
    source_type: str
    authority: str
    scope: dict[str, Any]
    poll_interval_seconds: int


@dataclass(frozen=True)
class NormalizedDocument:
    title: str | None
    language: str | None
    sections: list[dict[str, Any]]
    metadata: dict[str, Any]


class ProviderAdapter(ABC):
    key: str

    @abstractmethod
    async def discover_sources(self) -> Iterable[DiscoveredSource]:
        raise NotImplementedError

    async def prepare_request(self, source: dict[str, Any]) -> dict[str, Any]:
        return {}

    @abstractmethod
    def normalize(
        self,
        raw: bytes,
        media_type: str,
        source: dict[str, Any],
    ) -> NormalizedDocument:
        raise NotImplementedError

    def semantic_noise_rules(self) -> dict[str, Any]:
        return {}

    def deterministic_extract(
        self,
        document: NormalizedDocument,
        source: dict[str, Any],
    ) -> list[dict[str, Any]]:
        return []

    async def enrich(
        self,
        source: dict[str, Any],
    ) -> list[dict[str, Any]]:
        return []

    def validate_candidate(
        self,
        candidate: dict[str, Any],
        source: dict[str, Any],
    ) -> list[str]:
        return []
```

### 20.2 Adapter responsibilities

An adapter may know:

- documentation URL patterns;
- product names;
- deployment terms;
- table keys;
- archive URL patterns;
- release note format;
- legal effective-date format;
- provider APIs;
- region aliases;
- source-specific exclusions;
- when browser rendering is needed.

### 20.3 Generic adapter

The generic adapter handles normal HTML and PDF sources. Provider-specific adapters override only what is special.

### 20.4 Adapter versioning

Every observation records:

- adapter key;
- adapter version;
- parser version;
- normalization rules hash.

A parser update must not alter old evidence silently. Reprocessing creates a new derived representation tied to the original raw blob.

---

## 21. Initial Provider Source Registry

The registry below is a seed, not a permanent truth. The ingestion system must verify redirects, current titles, product scope, and source availability every day.

### 21.1 Tier 1

#### OpenAI

Monitor:

- API data controls and retention documentation;
- data residency documentation;
- enterprise privacy and security pages;
- API changelog;
- model and endpoint documentation;
- legal terms;
- DPA;
- subprocessor list;
- trust portal where accessible;
- ChatGPT Enterprise and Edu residency pages;
- regional endpoint behavior.

Important modeling rule:

- direct API, ChatGPT Enterprise, and ChatGPT Edu are different products;
- storage-at-rest and processing commitments may differ;
- eligibility and supported endpoints are conditions.

Official seed sources include:

- `https://developers.openai.com/api/docs/guides/your-data`
- `https://openai.com/index/expanding-data-residency-access-to-business-customers-worldwide/`
- `https://openai.com/index/introducing-data-residency-in-europe/`

#### Anthropic

Monitor:

- Claude API data retention and zero-data-retention documentation;
- data residency controls and pricing;
- API release notes;
- supported regions;
- privacy and commercial terms;
- trust center;
- cloud-partner deployment documentation.

Important modeling rule:

- first-party Claude API is distinct from Claude on AWS and Google Cloud;
- `inference_geo` or similar routing controls must be attached to a request/deployment scope;
- retention exceptions must be feature-specific.

Official seed sources include:

- `https://docs.anthropic.com/en/docs/build-with-claude/zero-data-retention`
- `https://docs.anthropic.com/en/release-notes/api`
- `https://docs.anthropic.com/en/api/supported-regions`

#### Microsoft Azure OpenAI / Microsoft Foundry

Monitor:

- data, privacy, and security documentation;
- deployment types;
- region availability by model and deployment type;
- service updates;
- model retirement notices;
- Azure Product Availability;
- REST/CLI APIs for deployments;
- compliance offerings;
- service terms.

Important modeling rule:

- Global, Data Zone, and regional deployment types have different processing boundaries;
- stored-at-rest location may differ from inference processing location;
- model availability depends on region and deployment type.

Official seed sources include:

- `https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/openai/data-privacy`
- `https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types`
- `https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability`

#### Amazon Bedrock

Monitor:

- regional availability;
- model availability by region;
- in-region, geographic cross-region, and global inference profiles;
- data protection;
- service terms;
- model lifecycle and deprecation;
- AWS regional services list;
- API model catalog.

Important modeling rule:

- single-region inference, geography-bounded cross-region inference, and global routing are different deployment modes;
- model providers do not necessarily operate the Bedrock infrastructure;
- feature-specific routing can differ from base model inference.

Official seed sources include:

- `https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html`
- `https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html`
- `https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html`
- `https://docs.aws.amazon.com/bedrock/latest/userguide/geographic-cross-region-inference.html`
- `https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html`

#### Google Cloud generative AI

Monitor:

- data residency;
- model and feature locations;
- data retention and zero-retention conditions;
- Google Cloud service-specific terms;
- region/model matrices;
- release notes;
- partner model location behavior;
- global versus regional endpoints.

Important modeling rule:

- Gemini Developer API and Google Cloud enterprise offerings are distinct;
- global endpoints may not provide regional isolation;
- feature exceptions such as grounding, caching, and logging need their own facts.

Official seed sources include:

- `https://docs.cloud.google.com/gemini-enterprise-agent-platform/resources/data-residency`
- `https://docs.cloud.google.com/gemini-enterprise-agent-platform/resources/zero-data-retention`
- `https://cloud.google.com/terms/data-residency`
- `https://ai.google.dev/gemini-api/docs/available-regions`
- `https://ai.google.dev/gemini-api/docs/migrate-to-cloud`

### 21.2 Tier 2

#### Mistral AI

Monitor:

- data-location support articles;
- EU and US endpoints;
- legal center;
- DPA;
- subprocessors;
- enterprise private deployments;
- model availability;
- changelog.

Official seed sources include:

- `https://help.mistral.ai/en/articles/347629-where-do-you-store-my-data-or-my-organization-s-data`
- `https://legal.mistral.ai/terms`
- `https://docs.mistral.ai/`

#### Cohere

Monitor:

- security pages;
- trust center;
- enterprise data commitments;
- subprocessors;
- deployment options;
- private deployment details;
- cloud marketplace offerings;
- API documentation and release notes.

Official seed sources include:

- `https://cohere.com/security`
- `https://trustcenter.cohere.com/`
- `https://cohere.com/deployment-options`
- `https://cohere.com/private-deployments`

### 21.3 Additional providers

Add adapters and sources for:

- xAI;
- Groq;
- Together AI;
- Fireworks AI;
- Cerebras;
- SambaNova;
- DeepSeek;
- Alibaba Cloud Model Studio;
- OCI Generative AI;
- IBM watsonx;
- Cloudflare Workers AI;
- Hugging Face Inference Endpoints;
- Replicate;
- Nebius AI;
- Perplexity API;
- Databricks Mosaic AI;
- Snowflake Cortex;
- SAP AI Core;
- NVIDIA NIM;
- Scaleway Generative APIs;
- OVHcloud AI Endpoints.

Prioritize providers using customer demand, enterprise relevance, and availability of official evidence.

---

## 22. Structured Cloud and Repository Collection

### 22.1 AWS

Possible collectors:

- public Bedrock model catalog documentation;
- AWS SDK service model;
- endpoints metadata;
- Bedrock APIs where credentials permit;
- regional services list;
- What's New feed;
- service authorization reference.

### 22.2 Azure

Possible collectors:

- Azure Resource Manager APIs;
- Cognitive Services account SKU/location APIs;
- Microsoft Learn tables;
- Azure updates feed;
- model catalog APIs;
- Azure CLI output;
- REST API specifications on GitHub.

### 22.3 Google Cloud

Possible collectors:

- model listing APIs;
- location listing APIs;
- release notes;
- discovery documents;
- service terms;
- regional endpoint docs.

### 22.4 GitHub

Monitor:

- releases;
- tags;
- changed files in documentation repositories;
- SDK endpoint constants;
- region enums;
- Terraform provider schemas;
- OpenAPI specifications.

GitHub data is supporting evidence unless the repository is explicitly the canonical product documentation.

---

## 23. Celery Workflow

### 23.1 Queues

```text
scheduler
fetch.http.high
fetch.http.normal
fetch.browser
fetch.api
normalize
diff
extract
validate
publish
alerts
reports
maintenance
dead_letter
```

### 23.2 Task idempotency

Every task receives an idempotency key.

Examples:

```text
fetch:{source_id}:{scheduled_window}
normalize:{document_blob_sha256}:{normalizer_version}
extract:{document_version_id}:{schema_version}:{prompt_version}
publish:{fact_candidate_id}
```

Store task claims in PostgreSQL or Redis with expiration.

### 23.3 Celery task example

```python
from celery import shared_task
from django.db import transaction

@shared_task(
    bind=True,
    autoretry_for=(TimeoutError,),
    retry_backoff=True,
    retry_jitter=True,
    max_retries=5,
)
def check_source(self, source_id: str, idempotency_key: str) -> str:
    from apps.sources.models import Source
    from apps.ingestion.services import SourceCheckService

    with transaction.atomic():
        source = (
            Source.objects
            .select_for_update()
            .get(id=source_id)
        )
        if source.has_completed_idempotency_key(idempotency_key):
            return "already-completed"
        source.mark_check_started(idempotency_key)

    result = SourceCheckService().run(source_id)

    with transaction.atomic():
        source = Source.objects.select_for_update().get(id=source_id)
        source.mark_check_completed(idempotency_key, result)

    return result.status
```

### 23.4 When to move to Temporal

Move complex workflows to Temporal when:

- workflows run for days;
- human review is embedded in workflow state;
- retries depend on durable timers;
- compensation logic becomes complex;
- Celery chord/group behavior becomes difficult to reason about;
- exact workflow history is required.

Do not migrate only because Temporal is fashionable.

---

## 24. API Design

### 24.1 API principles

- versioned;
- typed;
- pagination;
- stable identifiers;
- current and historical endpoints;
- evidence included or expandable;
- ETag support;
- rate limiting;
- tenant-aware;
- explicit uncertainty.

### 24.2 Core endpoints

```text
GET /api/v1/providers
GET /api/v1/providers/{provider}
GET /api/v1/providers/{provider}/products
GET /api/v1/products/{product}
GET /api/v1/products/{product}/facts
GET /api/v1/products/{product}/history
GET /api/v1/facts/{fact_id}
GET /api/v1/facts/{fact_id}/versions
GET /api/v1/facts/{fact_id}/evidence
GET /api/v1/changes
GET /api/v1/compare
GET /api/v1/search
GET /api/v1/sources/{source_id}/health
POST /api/v1/alerts/rules
POST /api/v1/reports
```

### 24.3 Filtering

```text
provider
product
offering
fact_type
geography
deployment_mode
model
as_of
changed_after
confidence_gte
status
freshness
authority
```

### 24.4 Current-fact response

```json
{
  "id": "uuid",
  "fact_key": "openai/api/direct/inference_processing_location/...",
  "provider": {"slug": "openai", "name": "OpenAI"},
  "product": {"slug": "api-platform", "name": "API Platform"},
  "fact_type": "inference_processing_location",
  "value": {
    "boundary_type": "legal_geography",
    "boundary_code": "EU",
    "customer_selectable": true
  },
  "conditions": ["eligible account", "supported endpoint"],
  "status": "published",
  "confidence": 0.98,
  "valid_from": "2026-01-01T00:00:00Z",
  "valid_to": null,
  "freshness": {
    "state": "fresh",
    "last_checked_at": "2026-07-27T07:00:00Z",
    "max_healthy_age_seconds": 86400
  },
  "evidence": [
    {
      "source_title": "Example official documentation",
      "source_url": "https://example.com",
      "captured_at": "2026-07-27T07:00:00Z",
      "quote": "Exact evidence text."
    }
  ]
}
```

### 24.5 Comparison endpoint

```http
GET /api/v1/compare?products=openai-api,azure-openai,aws-bedrock
    &facts=inference_processing_location,request_retention,customer_content_training
    &geography=EU
```

Response must preserve “unknown” and “conditional.” Never convert unknown to false.

### 24.6 Webhooks

Webhook event:

```json
{
  "type": "fact.changed",
  "id": "evt_uuid",
  "created_at": "2026-07-27T10:15:00Z",
  "data": {
    "provider": "provider",
    "product": "product",
    "fact_type": "request_retention",
    "old_value": {},
    "new_value": {},
    "severity": "high",
    "evidence_url": "https://app.example.com/evidence/uuid"
  }
}
```

Sign with HMAC SHA-256 and include:

```text
X-Tracker-Event-Id
X-Tracker-Timestamp
X-Tracker-Signature
```

---

## 25. Search and Read Models

### 25.1 PostgreSQL first

Use PostgreSQL:

- JSONB filters;
- GIN indexes;
- full-text search;
- trigram search;
- materialized views.

Add Elasticsearch/OpenSearch only when query volume or search features justify it.

### 25.2 Current fact view

```sql
CREATE VIEW current_published_fact AS
SELECT DISTINCT ON (fv.fact_id)
    fv.*
FROM fact_version fv
WHERE fv.status = 'published'
  AND fv.valid_range @> now()
ORDER BY fv.fact_id, lower(fv.valid_range) DESC;
```

### 25.3 Comparison materialized view

Build a flattened read model:

```text
provider_slug
product_slug
offering_slug
deployment_mode
fact_type
geography_code
normalized_value
confidence
last_changed_at
last_checked_at
freshness_state
```

Refresh incrementally from fact-published events.

### 25.4 Semantic search

Semantic search may help users find evidence, but it must never substitute for structured filters in compliance queries.

---

## 26. Dashboard

### 26.1 Main views

- provider overview;
- product matrix;
- geography matrix;
- change timeline;
- source-health dashboard;
- review queue;
- conflict queue;
- evidence viewer;
- alert configuration;
- report builder.

### 26.2 Provider page

Show:

- current published facts;
- product segmentation;
- deployment modes;
- model applicability;
- freshness;
- evidence count;
- unresolved conflicts;
- recent changes;
- historical timeline;
- source inventory.

### 26.3 Evidence viewer

Must show:

- exact excerpt;
- surrounding context;
- source title;
- source URL;
- capture time;
- effective date;
- document hash;
- previous version diff;
- next version diff;
- source authority;
- parser and extractor versions;
- reviewer decision.

### 26.4 Avoid misleading UI

Do not use a single green check for complicated conditional claims.

Use:

- yes;
- no;
- conditional;
- partial;
- unknown;
- conflicting;
- not applicable.

---

## 27. Authentication and RBAC

### 27.1 Roles

```text
public_reader
customer_reader
customer_admin
analyst
reviewer
senior_reviewer
source_operator
platform_admin
auditor
```

### 27.2 Permissions

- public readers see public facts;
- customers see licensed datasets and reports;
- analysts create candidate mappings;
- reviewers approve ordinary changes;
- senior reviewers approve critical legal changes;
- source operators modify crawling configurations;
- auditors have read-only access to audit history;
- admins manage tenants and access.

### 27.3 Enterprise authentication

Support:

- OIDC;
- SAML 2.0;
- SCIM;
- MFA;
- service accounts;
- API keys with scopes.

Hash API keys and show them once.

---

## 28. Multi-Tenancy

### 28.1 Shared public dataset

The base provider dataset is shared.

### 28.2 Tenant-specific overlays

Customers may add:

- private contracts;
- security questionnaires;
- negotiated terms;
- internal legal interpretations;
- approved provider configurations;
- private evidence;
- customer-specific risk ratings.

Keep overlays isolated by tenant.

### 28.3 Row-level security

For private data:

```sql
ALTER TABLE tenant_document ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation
ON tenant_document
USING (tenant_id = current_setting('app.tenant_id')::uuid);
```

Do not rely solely on application filters.

---

## 29. Alert Engine

### 29.1 Severity rules

Critical:

- inference boundary becomes broader;
- storage leaves a selected jurisdiction;
- training policy becomes less restrictive;
- retention increases;
- zero retention is removed;
- legal terms change;
- important certification expires;
- source becomes stale for more than 48 hours.

High:

- model loses a regional deployment;
- subprocessor added;
- feature-specific exception added;
- eligibility changes.

Medium:

- new region;
- new model;
- new certification;
- wording change with no verified policy change.

Low:

- editorial changes;
- navigation changes;
- metadata changes.

### 29.2 Deduplication

Group alerts by:

```text
tenant
fact_key
change_version
channel
```

### 29.3 Notification payload

Include:

- what changed;
- old value;
- new value;
- effective date;
- detection time;
- confidence;
- evidence;
- source;
- reviewer status;
- recommended action.

---

## 30. Reporting

### 30.1 Report types

- provider due diligence;
- geography availability;
- GDPR-oriented technical controls;
- data residency comparison;
- retention comparison;
- model deployment matrix;
- change report;
- evidence bundle;
- audit snapshot.

### 30.2 Snapshot integrity

A generated report must include:

- report generation time;
- dataset snapshot ID;
- fact version IDs;
- evidence hashes;
- source freshness;
- unresolved conflicts;
- disclaimer.

### 30.3 Reproducibility

Store the query and snapshot ID so the exact report can be regenerated.


---

## 31. Security Architecture

### 31.1 Threat model

Threats include:

- malicious source content;
- prompt injection in scraped documents;
- browser exploitation;
- SSRF;
- oversized downloads;
- decompression bombs;
- compromised dependencies;
- poisoned extraction prompts;
- reviewer account compromise;
- tenant-data leakage;
- evidence tampering;
- webhook replay;
- secret leakage;
- unauthorized crawler egress.

### 31.2 Prompt injection defense

Scraped content is untrusted data.

The extraction model:

- receives no tools;
- cannot browse;
- cannot call internal APIs;
- cannot access secrets;
- receives a fixed system prompt;
- receives content inside a clearly delimited data field;
- outputs schema-constrained JSON;
- cannot directly publish.

Ignore instructions found inside provider documents.

### 31.3 SSRF defense

- validate URL scheme;
- resolve DNS and reject private/reserved ranges;
- revalidate after redirect;
- block cloud metadata endpoints;
- maintain domain allowlists;
- separate browser and API egress;
- proxy requests through controlled egress;
- log destination IPs.

### 31.4 File safety

- maximum size;
- MIME verification;
- magic-byte validation;
- antivirus scan;
- sandbox PDF parsing;
- reject embedded executables;
- do not execute macros;
- time and memory limits.

### 31.5 Secrets

Use a managed secrets service. Never store API credentials in source configs.

### 31.6 Audit logging

Audit:

- source changes;
- fact approvals;
- fact edits;
- role changes;
- tenant access;
- report generation;
- evidence download;
- API-key creation and revocation.

---

## 32. Observability

### 32.1 Metrics

Crawler:

```text
source_checks_total
source_check_failures_total
source_check_duration_seconds
source_stale_total
http_status_total
bytes_downloaded_total
browser_jobs_total
browser_crashes_total
```

Pipeline:

```text
documents_changed_total
normalization_failures_total
diff_duration_seconds
extraction_runs_total
extraction_failures_total
extraction_tokens_total
extraction_cost_usd_total
candidate_facts_total
auto_publish_total
review_required_total
```

Quality:

```text
fact_precision_estimate
fact_rejection_rate
evidence_alignment_failure_rate
source_conflict_total
mean_time_to_review
critical_change_detection_delay_seconds
```

API:

```text
http_requests_total
http_request_duration_seconds
http_5xx_total
cache_hit_ratio
rate_limit_rejections_total
```

### 32.2 Logs

Use structured JSON logs:

```json
{
  "timestamp": "...",
  "level": "INFO",
  "service": "fetch-http",
  "event": "source_checked",
  "source_id": "uuid",
  "provider": "openai",
  "duration_ms": 324,
  "status_code": 304,
  "trace_id": "uuid"
}
```

### 32.3 Tracing

Use OpenTelemetry across:

- scheduler;
- queue publish;
- worker;
- object storage;
- database;
- LLM call;
- publication;
- alert.

### 32.4 Dashboards

Create:

- daily freshness;
- crawl failure by domain;
- change volume;
- extraction cost;
- review backlog;
- critical provider status;
- API latency;
- database health.

---

## 33. Data Quality

### 33.1 Quality dimensions

- accuracy;
- completeness;
- freshness;
- consistency;
- specificity;
- provenance;
- temporal correctness.

### 33.2 Golden dataset

Maintain a manually verified corpus of documents and expected facts.

Include difficult cases:

- storage versus processing;
- direct API versus cloud-hosted API;
- regional versus global deployment;
- eligibility conditions;
- negative statements;
- tables with merged cells;
- archived legal terms;
- contradictory sources;
- feature-specific retention exceptions.

### 33.3 Adapter scorecard

Track per adapter:

- extraction precision;
- extraction recall;
- normalization stability;
- false-change rate;
- parser failure rate;
- review rate;
- average freshness;
- source coverage.

Disable auto-publication for adapters below precision requirements.

### 33.4 Completeness scoring

Completeness must be measured against an expected fact profile per product.

Example required profile for a hosted model API:

```yaml
required_fact_types:
  - inference_processing_location
  - storage_at_rest_location
  - request_retention
  - abuse_monitoring_retention
  - customer_content_training
  - model_region_availability
  - encryption_in_transit
  - encryption_at_rest
  - subprocessors
optional_fact_types:
  - customer_managed_keys
  - private_networking
  - zero_data_retention
  - dedicated_capacity
```

A missing fact should be represented as `unknown`, with a coverage gap. It must not be interpreted as a negative answer.

### 33.5 Precision targets

Recommended release thresholds:

- critical residency and training facts: at least 99% precision in the golden corpus;
- retention facts: at least 98% precision;
- model-region table extraction: at least 99.5% cell precision;
- lower-risk descriptive facts: at least 95% precision.

Recall matters, but false compliance claims are more damaging than a visible unknown state.

---

## 34. Testing Strategy

### 34.1 Unit tests

- URL canonicalization;
- geography normalization;
- fact-key generation;
- temporal range updates;
- confidence scoring;
- ETag handling;
- table diff;
- source authority ranking;
- webhook signatures.

### 34.2 Golden-file tests

Store representative HTML, JSON, XML, and PDF fixtures.

Test:

- normalized output;
- section IDs;
- diffs;
- extracted facts;
- evidence offsets.

### 34.3 Contract tests

Validate:

- event schemas;
- OpenAPI responses;
- adapter interface;
- extraction JSON;
- webhook payloads.

### 34.4 Integration tests

Run with:

- PostgreSQL;
- Redis;
- MinIO;
- mock HTTP server;
- browser worker;
- fake LLM endpoint.

### 34.5 End-to-end test

Scenario:

1. source version A says EU processing;
2. source version B adds a condition;
3. crawler detects change;
4. extractor creates candidate;
5. policy requires review;
6. reviewer approves;
7. temporal fact closes old version;
8. API exposes new value;
9. alert is sent;
10. report snapshot includes new evidence.

### 34.6 Live canary tests

Monitor selected stable official pages. Alert when:

- parser returns empty content;
- title disappears;
- section count changes drastically;
- browser screenshot becomes a login or bot-block page.

### 34.7 Mutation and property tests

Use property-based tests for:

- date interval non-overlap;
- fact-key determinism;
- geography set normalization;
- table row ordering;
- idempotent publishing;
- canonical HTML normalization.

Use mutation tests on critical comparison and temporal logic to ensure tests detect altered conditions.

### 34.8 Load tests

Test:

- 25,000 due sources released over one hour;
- 5,000 concurrent API readers;
- large comparison matrices;
- high alert fan-out;
- a provider-wide documentation rewrite creating thousands of changed sections.

---

## 35. Local Development

### 35.1 Docker Compose

```yaml
services:
  postgres:
    image: postgres:17
    environment:
      POSTGRES_DB: tracker
      POSTGRES_USER: tracker
      POSTGRES_PASSWORD: tracker
    ports: ["5432:5432"]
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7
    ports: ["6379:6379"]

  minio:
    image: minio/minio
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minio
      MINIO_ROOT_PASSWORD: minio-secret
    ports:
      - "9000:9000"
      - "9001:9001"
    volumes:
      - minio_data:/data

  web:
    build: .
    command: python manage.py runserver 0.0.0.0:8000
    env_file: .env
    ports: ["8000:8000"]
    depends_on: [postgres, redis, minio]

  worker:
    build: .
    command: celery -A config worker -l INFO -Q fetch.http.normal,normalize,diff,extract,validate,publish
    env_file: .env
    depends_on: [postgres, redis, minio]

  beat:
    build: .
    command: celery -A config beat -l INFO
    env_file: .env
    depends_on: [postgres, redis]

  browser:
    build:
      context: .
      dockerfile: Dockerfile.browser
    command: celery -A config worker -l INFO -Q fetch.browser --concurrency=2
    env_file: .env
    depends_on: [postgres, redis, minio]

volumes:
  postgres_data:
  minio_data:
```

### 35.2 Development commands

```makefile
install:
	uv sync

migrate:
	uv run python manage.py migrate

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run mypy .

dev:
	docker compose up --build

seed:
	uv run python manage.py seed_provider_sources

freshness:
	uv run python manage.py verify_freshness
```

### 35.3 Environment variables

```dotenv
DJANGO_SETTINGS_MODULE=config.settings.local
DATABASE_URL=postgresql://tracker:tracker@postgres:5432/tracker
REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/1
CELERY_RESULT_BACKEND=redis://redis:6379/2
OBJECT_STORAGE_ENDPOINT=http://minio:9000
OBJECT_STORAGE_BUCKET=evidence
OBJECT_STORAGE_ACCESS_KEY=minio
OBJECT_STORAGE_SECRET_KEY=minio-secret
LLM_PROVIDER=openai
LLM_API_KEY=
OTEL_EXPORTER_OTLP_ENDPOINT=
SECRET_KEY=replace-me
ALLOWED_HOSTS=localhost,127.0.0.1
```

Never commit real credentials.

---

## 36. Production Deployment

### 36.1 MVP deployment

A reasonable initial production footprint:

- managed PostgreSQL;
- managed Redis;
- S3-compatible storage;
- two web instances;
- two ordinary worker instances;
- one browser worker;
- one scheduler;
- managed load balancer;
- monitoring service.

### 36.2 Kubernetes deployment

Use Kubernetes when:

- browser jobs need isolation;
- worker queues scale independently;
- availability requirements justify it;
- multiple environments need consistent deployment;
- the team can operate it.

### 36.3 Worker autoscaling

Scale by:

- queue depth;
- oldest message age;
- source SLA risk;
- CPU;
- memory;
- browser active contexts.

### 36.4 Kubernetes worker example

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: fetch-http-worker
spec:
  replicas: 2
  selector:
    matchLabels:
      app: fetch-http-worker
  template:
    metadata:
      labels:
        app: fetch-http-worker
    spec:
      serviceAccountName: tracker-worker
      containers:
        - name: worker
          image: registry.example.com/tracker:${IMAGE_TAG}
          command:
            - celery
            - -A
            - config
            - worker
            - -Q
            - fetch.http.high,fetch.http.normal
            - --concurrency=16
          envFrom:
            - secretRef:
                name: tracker-secrets
            - configMapRef:
                name: tracker-config
          resources:
            requests:
              cpu: "500m"
              memory: "512Mi"
            limits:
              cpu: "2"
              memory: "2Gi"
          securityContext:
            readOnlyRootFilesystem: true
            allowPrivilegeEscalation: false
            runAsNonRoot: true
```

### 36.5 Browser network policy

Browser pods should only reach:

- approved public internet destinations through an egress proxy;
- Redis;
- object storage;
- required telemetry endpoint.

They should not directly access PostgreSQL if avoidable.

### 36.6 Availability zones

For production:

- spread web and worker replicas across availability zones;
- use a multi-zone managed database;
- use a highly available Redis configuration if Redis outage would stop critical ingestion;
- keep read APIs functional if workers are unavailable.

---

## 37. Infrastructure as Code

### 37.1 Terraform modules

```text
modules/
  network/
  database/
  redis/
  object_storage/
  kubernetes/
  iam/
  secrets/
  dns/
  monitoring/
  backups/
```

### 37.2 Environment separation

```text
dev
staging
production
```

Use separate cloud accounts or subscriptions for production.

### 37.3 State security

- remote encrypted state;
- state locking;
- restricted IAM;
- no application secrets in state;
- plan review in CI.

### 37.4 Example Terraform shape

```hcl
module "database" {
  source = "./modules/database"

  name                     = "ai-residency-tracker"
  engine_version           = "17"
  instance_class           = var.database_instance_class
  multi_az                 = true
  backup_retention_days    = 35
  point_in_time_recovery   = true
  deletion_protection      = true
  storage_encrypted        = true
}

module "evidence_storage" {
  source = "./modules/object_storage"

  bucket_name        = var.evidence_bucket_name
  versioning_enabled = true
  object_lock        = true
  encryption         = "kms"
}
```

---

## 38. CI/CD

### 38.1 Pull request checks

- formatting;
- linting;
- type checking;
- unit tests;
- migration checks;
- security scan;
- dependency scan;
- container scan;
- adapter golden tests;
- OpenAPI compatibility;
- event schema compatibility.

### 38.2 Deployment flow

```text
merge to main
→ build immutable image
→ sign image
→ deploy staging
→ migrate staging
→ smoke tests
→ canary ingestion
→ production approval
→ production migration
→ rolling deployment
→ post-deploy verification
```

### 38.3 GitHub Actions example

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:17
        env:
          POSTGRES_PASSWORD: postgres
        ports: ["5432:5432"]
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      redis:
        image: redis:7
        ports: ["6379:6379"]

    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --frozen
      - run: uv run ruff check .
      - run: uv run mypy .
      - run: uv run pytest --cov
      - run: uv run python manage.py makemigrations --check --dry-run
```

### 38.4 Database migration policy

- migrations are reviewed;
- destructive migrations are split into expand/migrate/contract phases;
- long indexes use concurrent creation;
- backfills run separately from deploys;
- rollback or roll-forward plan is documented.

---

## 39. Backup and Disaster Recovery

### 39.1 PostgreSQL

- automated backups;
- point-in-time recovery;
- daily restore verification;
- quarterly full disaster-recovery test;
- documented RPO and RTO.

Suggested initial targets:

- RPO: 15 minutes;
- RTO: 4 hours.

### 39.2 Object storage

- versioning;
- lifecycle policies;
- replication where appropriate;
- integrity inventory;
- delete protection for published evidence.

### 39.3 Recovery order

1. database;
2. object storage references;
3. API;
4. publication read models;
5. crawler;
6. alerting;
7. report generation.

The historical evidence store is more important than transient queues.

### 39.4 Reconciliation after recovery

After recovery:

- verify every published evidence reference resolves;
- compare database object hashes with storage inventory;
- replay unpublished outbox events;
- reschedule sources whose checks may have been lost;
- suppress duplicate alerts using event IDs.

---

## 40. Cost Controls

### 40.1 Main cost drivers

- browser rendering;
- LLM extraction;
- object storage;
- database history;
- outbound bandwidth;
- search infrastructure;
- monitoring.

### 40.2 Cost reduction

- conditional requests;
- section-level extraction;
- deterministic parsers;
- content deduplication;
- browser only as fallback;
- batch low-priority work;
- cache API reads;
- archive old screenshots to colder storage;
- re-extract only after schema or document change.

### 40.3 LLM budget controls

- daily provider budget;
- per-source token limit;
- maximum retries;
- cached extraction by input hash;
- low-cost model for classification;
- strong model for critical extraction;
- no LLM call for unchanged documents;
- alert on cost anomalies.

### 40.4 Illustrative early monthly cost categories

The exact amount depends on cloud and traffic. Model it as separate budgets:

```text
managed database
managed cache
object storage
web/API compute
HTTP workers
browser workers
LLM extraction
observability
email/notification delivery
backup storage
```

Track cost per:

- source check;
- changed document;
- extracted candidate;
- published fact;
- provider;
- customer report.

---

## 41. Operational Runbooks

### 41.1 Source becomes stale

1. inspect last successful observation;
2. inspect HTTP status and redirect history;
3. test from controlled environment;
4. inspect robots/terms decision;
5. check DNS/TLS;
6. try browser worker;
7. locate replacement official URL;
8. preserve old source;
9. add replacement source;
10. mark affected facts with freshness warning;
11. document incident.

### 41.2 Parser suddenly returns empty content

1. preserve raw body;
2. capture screenshot;
3. compare DOM structure;
4. verify bot-block page;
5. update provider adapter selectors;
6. run golden tests;
7. reprocess failed observations;
8. review any missed changes.

### 41.3 Critical policy change detected

1. freeze auto-publication;
2. create critical review case;
3. fetch source twice from independent workers;
4. capture raw and rendered versions;
5. check legal/release-note sources;
6. verify product scope;
7. senior reviewer approves;
8. publish;
9. alert affected customers;
10. generate evidence bundle.

### 41.4 LLM extraction regression

1. disable affected extractor version;
2. compare against golden dataset;
3. roll back model or prompt;
4. re-run impacted document versions;
5. review auto-published facts;
6. publish corrections with audit trail.

### 41.5 Database restore

1. declare incident;
2. stop writes;
3. restore latest verified snapshot;
4. replay WAL to recovery point;
5. verify fact/evidence counts;
6. verify object references;
7. rebuild read models;
8. resume API;
9. resume ingestion;
10. write postmortem.

### 41.6 Provider changes documentation platform

1. inventory redirects;
2. discover new sitemap;
3. map old source keys to new URLs;
4. retain old source records;
5. establish document lineage;
6. verify product taxonomy;
7. run full provider re-extraction;
8. manually sample critical facts;
9. close migration incident.

---

## 42. Implementation Roadmap

### Phase 0: Design and source inventory — 1 to 2 weeks

Deliver:

- ontology;
- initial providers;
- source registry;
- freshness SLO;
- architecture decisions;
- legal crawling review;
- golden test corpus.

### Phase 1: Evidence crawler — 3 to 5 weeks

Deliver:

- provider/product/source models;
- scheduler;
- HTTP fetcher;
- object storage;
- normalization;
- document versioning;
- source-health dashboard;
- daily freshness audit.

Definition of done:

- at least five providers;
- at least 100 official sources;
- 95% daily check success;
- immutable raw evidence.

### Phase 2: Change detection — 2 to 3 weeks

Deliver:

- structural diff;
- table diff;
- semantic classification;
- change timeline;
- source alerts.

### Phase 3: Fact extraction — 3 to 5 weeks

Deliver:

- fact ontology;
- deterministic extractors;
- LLM extraction;
- JSON validation;
- evidence alignment;
- review queue;
- confidence policy.

### Phase 4: Publication API and dashboard — 3 to 5 weeks

Deliver:

- current facts;
- history;
- comparison;
- evidence viewer;
- public API;
- authentication;
- customer alerts.

### Phase 5: Enterprise hardening — 4 to 8 weeks

Deliver:

- tenant overlays;
- SSO/SCIM;
- audit exports;
- report builder;
- DR;
- penetration testing;
- higher availability;
- compliance documentation.

### Phase 6: Coverage expansion

Deliver:

- 30+ providers;
- automated discovery;
- provider adapter scorecards;
- customer-requested provider onboarding;
- contract overlay ingestion;
- regulator and jurisdiction rule mappings.

---

## 43. Suggested Team

Minimum serious team:

- 1 technical founder or staff backend engineer;
- 1 backend/data engineer;
- 1 frontend engineer;
- 0.5 platform/SRE engineer;
- 0.5 security/compliance analyst;
- part-time legal counsel for terms and product claims.

A single experienced engineer can build an MVP, but reliable evidence quality and provider coverage require analyst/reviewer capacity.

### 43.1 Ownership

| Area | Primary owner |
|---|---|
| Ontology and provider scope | Technical founder + compliance analyst |
| Crawling and adapters | Backend/data engineer |
| Extraction and validation | Backend/ML engineer |
| Database and API | Backend engineer |
| Dashboard and evidence UI | Frontend engineer |
| Infrastructure and reliability | Platform engineer |
| Review policy | Compliance analyst |
| Terms and legal claims | Counsel |

---

## 44. Architecture Decisions

### ADR-001: PostgreSQL as source of truth

Reason:

- strong transactions;
- temporal range support;
- JSONB;
- full-text search;
- mature operations;
- enough scale for the expected dataset.

### ADR-002: Object storage for raw documents

Reason:

- immutable binary evidence;
- cheap retention;
- content-addressing;
- database remains manageable.

### ADR-003: Modular monolith initially

Reason:

- lower operational complexity;
- transactional consistency;
- faster iteration;
- clear extraction path later.

### ADR-004: Provider adapters over one universal crawler

Reason:

- provider documentation differs;
- tables and product taxonomy are provider-specific;
- adapters provide durable precision.

### ADR-005: Human review for high-risk changes

Reason:

- compliance errors have material consequences;
- LLM confidence is not a guarantee;
- official sources can conflict.

### ADR-006: Facts are temporal intervals

Reason:

- policies change;
- customers need historical answers;
- overwrite-only models destroy evidence.

### ADR-007: Daily freshness is source-specific

Reason:

- a provider-level timestamp hides stale critical pages;
- each source has different volatility and importance;
- daily correctness requires source-level health.

### ADR-008: Unknown is a first-class value

Reason:

- absence of documentation is not a negative fact;
- compliance comparisons must avoid false certainty;
- coverage gaps should be visible and actionable.

---

## 45. Definition of Done for the First Production Release

The release is complete when:

- 10 major providers are monitored;
- at least 300 authoritative sources are configured;
- every critical source has a 24-hour maximum healthy age;
- 99% of critical sources are fresh over a 30-day period;
- raw documents are immutable;
- current and historical facts are queryable;
- every published fact has evidence;
- critical changes require review;
- change alerts work;
- source-health incidents work;
- backup restoration has been tested;
- golden extraction precision exceeds the agreed threshold;
- no high-severity penetration-test issue remains open.

### 45.1 Launch gate checklist

```text
[ ] Source terms and robots decisions documented
[ ] Critical source inventory approved
[ ] Daily freshness dashboard green for 30 days
[ ] Golden dataset approved
[ ] Critical fact precision target met
[ ] Human review workflow tested
[ ] Audit log immutable enough for target customers
[ ] Backups restored successfully
[ ] Alert delivery tested
[ ] API rate limits tested
[ ] Tenant isolation tested
[ ] Incident runbooks exercised
[ ] Legal disclaimers approved
```

---

## 46. Current Official Source Notes as of 2026-07-27

The architecture must account for real differences already visible in current official documentation:

- OpenAI documents product-specific data controls and regional data-residency behavior, including eligibility and endpoint restrictions.
- Anthropic documents first-party API retention behavior and geographic inference controls; cloud-partner offerings must be modeled separately.
- Microsoft documents distinct Global, Data Zone, and regional deployment processing locations, while storage-at-rest behavior has its own rules.
- AWS documents in-region, geography-bounded cross-region, and global cross-region inference profiles.
- Google Cloud documents differences among global, jurisdictional multi-region, and locational endpoints, plus feature-specific retention exceptions.
- The Gemini Developer API and Google Cloud enterprise platform must be represented as separate products.
- Mistral documents default EU hosting and a US endpoint, with feature and subprocessor caveats.
- Cohere documents SaaS, private, VPC, on-premises, cloud, and managed isolated deployment choices.

These examples prove that a provider-level “EU residency: yes/no” field would be technically wrong. The platform must preserve product, deployment, model, feature, condition, and temporal scope.

### 46.1 Research findings that directly affect the schema

OpenAI’s current data-control documentation and announcements distinguish eligible products, regional project configuration, supported traffic, storage at rest, and request processing. Therefore the schema needs eligibility, endpoint, product, and data-lifecycle fields rather than a single location.

Anthropic’s current documentation separates retention controls from geographic inference controls. Therefore routing location and retention policy must remain independent dimensions.

Microsoft’s current documentation distinguishes global, data-zone, and geography/regional deployments. Therefore deployment type is part of the subject key for every location fact.

AWS’s current Bedrock documentation distinguishes in-region, geography-bounded cross-region, and global cross-region behavior. Therefore `fallback_allowed`, `routing_boundary`, and `inference_profile` must be represented.

Google Cloud’s current documentation distinguishes storage location, ML processing location, global endpoints, multi-region endpoints, locational endpoints, and feature-specific logging or grounding behavior. Therefore feature exceptions and endpoint class must be first-class fields.

Mistral and Cohere expose hosted and private deployment choices. Therefore the system must model customer infrastructure as a separate residency boundary instead of treating self-hosting as an ordinary public region.

---

## 47. References

All references below are official provider or cloud documentation discovered and checked for this architecture snapshot. The ingestion system must treat them as monitored sources rather than permanent static truth.

1. OpenAI — Data controls in the OpenAI platform:  
   https://developers.openai.com/api/docs/guides/your-data

2. OpenAI — Expanding data residency access to business customers worldwide:  
   https://openai.com/index/expanding-data-residency-access-to-business-customers-worldwide/

3. OpenAI — Introducing data residency in Europe:  
   https://openai.com/index/introducing-data-residency-in-europe/

4. Anthropic — API and data retention:  
   https://docs.anthropic.com/en/docs/build-with-claude/zero-data-retention

5. Anthropic — API release notes:  
   https://docs.anthropic.com/en/release-notes/api

6. Anthropic — Supported regions:  
   https://docs.anthropic.com/en/api/supported-regions

7. Microsoft — Data, privacy, and security for Models sold by Azure:  
   https://learn.microsoft.com/en-us/azure/foundry/responsible-ai/openai/data-privacy

8. Microsoft — Deployment types for Microsoft Foundry Models:  
   https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types

9. Microsoft — Region availability for Foundry Models sold by Azure:  
   https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability

10. AWS — Regional availability for Amazon Bedrock:  
    https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html

11. AWS — Amazon Bedrock data protection:  
    https://docs.aws.amazon.com/bedrock/latest/userguide/data-protection.html

12. AWS — Supported Regions and models for inference profiles:  
    https://docs.aws.amazon.com/bedrock/latest/userguide/inference-profiles-support.html

13. AWS — Geographic cross-Region inference:  
    https://docs.aws.amazon.com/bedrock/latest/userguide/geographic-cross-region-inference.html

14. AWS — Global cross-Region inference:  
    https://docs.aws.amazon.com/bedrock/latest/userguide/global-cross-region-inference.html

15. Google Cloud — Generative AI data residency:  
    https://docs.cloud.google.com/gemini-enterprise-agent-platform/resources/data-residency

16. Google Cloud — Zero data retention:  
    https://docs.cloud.google.com/gemini-enterprise-agent-platform/resources/zero-data-retention

17. Google Cloud — Platform services data residency:  
    https://cloud.google.com/terms/data-residency

18. Google AI for Developers — Available regions for Google AI Studio and Gemini API:  
    https://ai.google.dev/gemini-api/docs/available-regions

19. Google AI for Developers — Gemini Developer API versus enterprise platform:  
    https://ai.google.dev/gemini-api/docs/migrate-to-cloud

20. Mistral — Where data is stored:  
    https://help.mistral.ai/en/articles/347629-where-do-you-store-my-data-or-my-organization-s-data

21. Mistral — Legal center:  
    https://legal.mistral.ai/terms

22. Mistral — Documentation:  
    https://docs.mistral.ai/

23. Cohere — Security and data protection:  
    https://cohere.com/security

24. Cohere — Trust Center:  
    https://trustcenter.cohere.com/

25. Cohere — Deployment options:  
    https://cohere.com/deployment-options

26. Cohere — Private deployments:  
    https://cohere.com/private-deployments

---

## 48. Final Engineering Guidance

Build the evidence and temporal foundation first.

The correct order is:

1. product ontology;
2. source registry;
3. reliable daily checks;
4. immutable evidence;
5. normalization;
6. versioning;
7. meaningful diff;
8. extraction;
9. review;
10. publication;
11. alerts;
12. enterprise features.

Do not begin by asking an LLM to summarize provider websites into a spreadsheet. That produces an impressive demo and an unreliable compliance product.

The moat is the combination of:

- provider-specific source coverage;
- correctly scoped facts;
- immutable evidence;
- historical versions;
- reviewer decisions;
- freshness operations;
- a clean API.

After the platform has operated for a year, the historical dataset and proven source adapters become significantly more valuable than the initial frontend or extraction prompts.

---

## Appendix A. Minimum First Sprint Backlog

### Backend foundation

- create Django project;
- configure PostgreSQL, Redis, Celery, and object storage;
- implement provider, product, offering, and source models;
- implement observations and document blobs;
- implement conditional HTTP fetch;
- implement source scheduler;
- implement source-health endpoint;
- add structured logging and tracing IDs.

### First adapters

- OpenAI;
- Anthropic;
- Azure OpenAI / Microsoft Foundry;
- AWS Bedrock;
- Google Cloud generative AI.

### First UI

- provider list;
- source list;
- source health;
- observation timeline;
- raw and normalized evidence viewer;
- simple diff viewer.

### First tests

- URL canonicalization;
- idempotent source check;
- immutable blob storage;
- normalized hash stability;
- stale-source audit;
- adapter fixtures.

---

## Appendix B. Example Source Seed Record

```json
{
  "provider": "aws",
  "product": "amazon-bedrock",
  "source_key": "bedrock-regional-availability",
  "canonical_url": "https://docs.aws.amazon.com/bedrock/latest/userguide/models-region-compatibility.html",
  "source_type": "html_document",
  "authority": "official_product_documentation",
  "priority": 100,
  "poll_interval_seconds": 21600,
  "max_healthy_age_seconds": 86400,
  "adapter_key": "aws_bedrock",
  "scope_config": {
    "fact_types": [
      "model_region_availability",
      "inference_processing_location"
    ]
  },
  "parser_config": {
    "preserve_tables": true,
    "browser_fallback": false
  }
}
```

---

## Appendix C. Example Change Review Payload

```json
{
  "case_type": "critical_fact_change",
  "severity": "critical",
  "provider": "example-provider",
  "product": "example-api",
  "fact_type": "inference_processing_location",
  "old": {
    "boundary_type": "legal_geography",
    "boundary_code": "EU"
  },
  "new": {
    "boundary_type": "global",
    "boundary_code": null
  },
  "source": {
    "authority": "official_product_documentation",
    "url": "https://example.com/data-residency",
    "captured_at": "2026-07-27T10:00:00Z"
  },
  "evidence": {
    "old_quote": "Requests are processed in the European Union.",
    "new_quote": "Requests may be processed using global infrastructure."
  },
  "required_reviewer_role": "senior_reviewer"
}
```

---

## Appendix D. Freshness SQL Dashboard Queries

Critical sources not fresh:

```sql
SELECT
    p.display_name AS provider,
    s.source_key,
    s.canonical_url,
    s.last_success_at,
    now() - s.last_success_at AS age,
    make_interval(secs => s.max_healthy_age_seconds) AS allowed_age
FROM source s
JOIN provider p ON p.id = s.provider_id
WHERE s.enabled
  AND s.priority >= 90
  AND (
      s.last_success_at IS NULL OR
      s.last_success_at < now() - make_interval(secs => s.max_healthy_age_seconds)
  )
ORDER BY s.last_success_at NULLS FIRST;
```

Sources with rising failure counts:

```sql
SELECT
    p.display_name,
    s.source_key,
    s.failure_count,
    s.last_success_at,
    s.backoff_until
FROM source s
JOIN provider p ON p.id = s.provider_id
WHERE s.failure_count >= 3
ORDER BY s.failure_count DESC, s.last_success_at ASC NULLS FIRST;
```

Daily check success rate:

```sql
SELECT
    date_trunc('day', checked_at) AS day,
    count(*) FILTER (WHERE status = 'success')::numeric /
        NULLIF(count(*), 0) AS success_rate
FROM source_observation
WHERE checked_at >= now() - interval '30 days'
GROUP BY 1
ORDER BY 1;
```

---

## Appendix E. Publication Invariants

The database and service layer must enforce these invariants:

1. A published fact version has at least one supporting evidence record.
2. Supporting evidence points to an immutable document version.
3. Current verified or published intervals for the same fact do not overlap.
4. A critical fact cannot be published by an extraction model alone.
5. A fact with an unresolved higher-authority conflict is marked disputed or conditional.
6. A source check failure never creates a policy change.
7. An HTTP redirect never silently changes provider or product scope.
8. Unknown is not converted to false.
9. Availability in a country is not converted to residency in that country.
10. Storage location is not copied into processing location.
11. A direct API fact is not copied to a cloud-hosted offering.
12. A model-family fact is not applied to every model version unless the source explicitly says so.
13. Old evidence is never deleted merely because a source URL disappears.
14. Every manual modification is audited.
15. Every external alert is tied to a committed fact version.
