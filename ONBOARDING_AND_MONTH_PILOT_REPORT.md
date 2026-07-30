# Shadow-AI Register: onboarding and month-pilot assessment

**Assessment date:** 29 July 2026  
**Method:** Playwright browser testing against the live local application, supported by API inspection and code review  
**Personas:** non-technical manager, technical manager, IT administrator, employee representative, and vendor onboarding specialist  
**Organisations:** Fyresdal kommune, VEXOS AS, and Northstar Digital AS (one-month pilot)

## Executive verdict

The application is a credible technical MVP and a useful inventory viewer. It is not yet a product that Fyresdal kommune or a large enterprise should operate without intensive vendor support.

The strongest part is the narrow, privacy-conscious data model: aggregate counts, explicit scope-risk explanations, department suppression below the k-anonymity threshold, tenant isolation, and a clear distinction between vendor risk, permission risk, and use-case risk. The core inventory interactions worked in Playwright, including keyboard tab navigation and a 390 px viewport.

The weakest part is the trust boundary around onboarding and operations. The dashboard calls an unverified credential pair “Connected,” stores the full API key in browser local storage, has no named-user authentication or roles, and permits a notice record with “no consultation recorded” to unlock scanning. Provisioning the tenant and identity-provider credential happens outside the product by CLI. There is no setup wizard, connection test, coverage statement, scan history, task ownership, export, notification, evidence trail, or visible audit log.

**Recommendation: no production go-live yet.** Proceed only as a controlled design-partner pilot with synthetic or explicitly approved data. A production decision should wait until the P0 trust and governance issues below are resolved and the product passes the proposed acceptance gates.

## What was actually tested

The following browser behavior was exercised with Playwright:

- fresh onboarding in isolated browser contexts for Fyresdal kommune and VEXOS AS;
- empty and valid compliance-notice submissions;
- scanning before an identity-provider credential exists;
- 15 rapid refresh clicks per onboarding;
- invalid tenant/key reconnection, then recovery with the correct pair;
- a narrow 390 × 844 viewport;
- five cycles of repeated refreshes, page reloads, Change/Cancel, and reconnect behavior;
- simulated network disconnection and reconnection;
- credential persistence after reload;
- known/unknown inventory tabs, keyboard navigation, filtering, and sorting;
- expanded tool details, scope-risk reasons, and department breakdowns;
- saving a use-case assessment and confirming the AI Act tier changed;
- attempting local-AI enrichment while that service was disabled.

The month-pilot abuse simulation generated 45 API requests, including 32 inventory reads and 12 compliance-notice reads. The application recovered after the simulated outage and cleared the error after a successful refresh. The application also retained the complete API credential in local storage.

To test the inventory UI without access to a real customer identity provider, representative aggregate grants were inserted through the application's own pipeline using its fixture collector. This validates the dashboard and classification journey, not the completeness of Google Workspace or Entra discovery against a real tenant. The “one month” interview is a compressed, evidence-based role-play, not a literal month of elapsed testing.

## Onboarding 1: Fyresdal kommune

### Meeting simulation

**Onboarding specialist:** “We first create your tenant and one API key through our operator tooling. Your IT administrator separately provisions read-only access to Google Workspace or Microsoft Entra. In the dashboard, you record employee notice and consultation before scanning.”

**Non-technical manager:** “What decision will this dashboard let the municipal executive team make?”

**Onboarding specialist:** “It identifies AI-related OAuth applications, aggregates the number of users, and highlights vendor, permission, and use-case risk. It does not prove that all employee AI use has been found, and it does not itself decide whether an application is lawful or approved.”

**Manager:** “Then the title ‘Shadow-AI Register’ is stronger than the evidence. Where does the board see the discovery coverage, unresolved decisions, accountable owner, or due date?”

**Finding:** It does not. The home view reports tool counts and risk counts, but no coverage denominator, decision state, accountable owner, due date, or management summary. A board could mistake a neat inventory for complete assurance.

**Technical manager:** “Show me the architecture, sub-processors, EEA region, retention, backup, recovery objectives, penetration-test evidence, and security incident process. Can we integrate findings with our governance system?”

**Onboarding specialist:** “The repository documents EEA-only intent, encrypted identity-provider credentials, aggregate storage, tenant isolation, and internal audit logging. The tested dashboard does not expose deployment region, retention controls, sub-processors, security attestations, backup status, webhooks, or integrations.”

**Finding:** The privacy design is promising, but procurement evidence is not packaged in-product. “EEA-only” is an assertion until deployment evidence and supplier commitments are attached.

**IT administrator:** “Exactly what permissions do you require, why, and how can I validate them before granting access? Can I use our SSO and give the compliance officer read-only access?”

**Onboarding specialist:** “Today, I give you CLI instructions. The dashboard accepts a tenant UUID and API key. It has no identity-provider setup wizard, permission explainer, connection test, SSO, named users, or role-based access.”

**IT administrator:** “The product says ‘Connected’ before proving anything. I entered `not-a-uuid` and a bad key; it still displayed ‘Connected — tenant not-a-uu…’ while showing ‘Invalid or revoked API key.’ That is a trust-breaking state.”

**Finding:** Confirmed in Playwright. Connection status reflects “fields are non-empty,” not successful authentication or a healthy identity-provider integration.

**Employee representative:** “Will you identify a person who uses a sensitive tool? Can a manager infer someone from a department count? What exactly were employees told, and can they see or challenge the record?”

**Onboarding specialist:** “The stored inventory is aggregate and department results below the configured k-anonymity threshold are suppressed. Individual identifiers are intended to exist only transiently during collection. The dashboard does not provide an employee-facing notice, access channel, challenge workflow, or proof that the notice was delivered.”

**Employee representative:** “I left ‘Employee representatives were consulted’ unchecked and provided no consultation date. The app still accepted the record and enabled scanning. What does this gate actually guarantee?”

**Finding:** It guarantees only that a record exists. It does not guarantee that consultation occurred, that a notice was distributed, or that an employee representative acknowledged it. The UI accurately summarizes “no consultation recorded,” but scanning is nevertheless enabled.

### Fyresdal experience

The onboarding is understandable only when an expert stands beside the customer. The compliance gate creates a valuable pause, and the privacy explanations would reduce employee concern. However, the municipality must coordinate procurement, legal review, employee representation, identity administration, and operational ownership. The product currently offers one form where it needs an auditable multi-party readiness process.

Fyresdal's likely go-live response would be: “We like the data minimisation and will continue a sandbox pilot, but we cannot accept a shared API key, unverifiable connection state, self-attested consultation, or an unexplained discovery boundary.”

### What Fyresdal needs next

1. Named-user SSO, municipal identity federation, least-privilege roles, MFA inheritance, session expiry, and emergency access procedures.
2. A readiness checklist with separate approvals from service owner, security, privacy/legal, and employee representative.
3. Evidence attachments for notice delivery and consultation, immutable version history, and a configurable policy that can require consultation before scanning.
4. A plain-language “what this scan can and cannot see” statement on every report.
5. A DPIA/procurement pack: processing purposes, data map, retention/deletion, hosting region, sub-processors, incident terms, backup/restore evidence, and technical controls.
6. Accessible employee notice and challenge routes, with contact information and a change log.

## Onboarding 2: VEXOS AS

### Meeting simulation

**Onboarding specialist:** “For VEXOS, we will connect Entra, scan read-only grant metadata, classify sensitive permissions, and assign use-case assessments.”

**Non-technical manager:** “How quickly can I see exposure by business unit, trend, financial materiality, and whether risk is going up or down?”

**Onboarding specialist:** “The current dashboard shows current counts and department breakdowns where anonymity permits. It has no trend chart, prior-scan comparison, cost exposure, control status, or executive export.”

**Manager:** “Then I have a list, not a management system. Who owns ChatGPT? Is it approved, tolerated, blocked, or under review? When will the finding close?”

**Finding:** None of those workflow states exists in the current UI.

**Technical manager:** “What is the confidence model? Why is every seeded app ‘high risk’ in the headline when vendor risk varies?”

**Onboarding specialist:** “The ‘High risk’ total is a union: vendor high risk, high/unacceptable scope risk, or high/unacceptable assessed use-case risk. The row exposes the three dimensions separately.”

**Technical manager:** “That is defensible internally but ambiguous at board level. Four ‘high risk’ tools can mean four very different things. The headline needs a definition and drill-down.”

**Finding:** Confirmed. In the representative dataset, all four tools counted as high risk because their granted scopes were high risk, although only one vendor was rated high and the use cases had not initially been assessed.

**IT administrator:** “Can the collector handle pagination, throttling, incremental scans, consent changes during a scan, revoked credentials, and a tenant with 100,000 grants? What is the progress indicator and retry policy?”

**Onboarding specialist:** “The UI provides only ‘Scanning…’ and then a refreshed inventory. It exposes no progress, phase, estimated duration, retry state, checkpoint, last successful scan, or scan history.”

**IT administrator:** “Can I test the Entra credential before the legal gate? Can I rotate the client secret without vendor support? Can separate environments and business units have different policies?”

**Finding:** Not from the dashboard. Credential setup and rotation remain operator CLI actions.

**Employee:** “You found an app grant, but did I actually use the AI feature? Is a stale OAuth consent treated as active usage? Can my team see why the result exists without exposing individuals?”

**Onboarding specialist:** “The product reports observed grants and ‘last seen’ as scan observation time. It should not be presented as proof of feature use, prompt submission, or recent human activity. Department aggregates are shown only above the anonymity floor.”

**Employee:** “The label ‘Users’ and ‘Last seen’ imply more behavioral certainty than that answer. Rename them.”

**Finding:** This is a serious semantic risk. Better labels would be “Accounts with observed grant” and “Grant observed in latest scan,” accompanied by source and collection timestamp.

### VEXOS experience

VEXOS would move faster than Fyresdal because it can supply an Entra administrator and security engineering support. Its standards would also be harsher. The product's deterministic scope explanations and separation of AI Act use-case risk from vendor risk are strong. The absence of automation, lifecycle workflow, enterprise identity, exports, and operational evidence makes it unsuitable as a system of record.

VEXOS's likely go-live response would be: “Useful discovery component; not yet an enterprise control plane. Integrate it into our IAM and GRC operating model before calling it production.”

### What VEXOS needs next

1. SAML/OIDC SSO, SCIM or group mapping, roles such as Viewer, Assessor, IT Operator, Compliance Approver, and Tenant Owner, plus separation of duties.
2. Connection health, explicit permission inventory, credential rotation, expiry warnings, and test-before-scan.
3. Background job execution with progress, cancellation, bounded retries, idempotency, last-success state, and scan-history comparison.
4. Finding workflow: owner, business sponsor, approval state, exception, compensating control, due date, comments, and evidence.
5. CSV/PDF/API export, webhooks, and connectors for ticketing, SIEM, and GRC.
6. Scale tests at realistic grant counts and IdP rate limits, with published performance objectives.

## One-month pilot interview: Northstar Digital AS

Northstar's pilot user was deliberately impatient and inconsistent: they clicked Refresh repeatedly, reloaded pages during activity, opened and cancelled credential changes, supplied bad credentials, disconnected the network, reconnected it, switched tabs by keyboard, sorted repeatedly, filtered to no results, and reopened the app expecting state to persist.

### Interview transcript

**Pilot manager:** “After a month, what changed? I still cannot compare this week with last week, prove that all directories were scanned, or export an action list for the risk committee.”

**Product answer:** The current product cannot provide those outcomes. It shows the latest materialized inventory only.

**Pilot technical manager:** “The summary said four high-risk tools. One was an unknown app whose name fuzzy-matched Perplexity at roughly 86% confidence. Why should anyone trust that?”

**Product answer:** The possible match is advisory and did not alter classification. That guardrail is good. The suggestion is nevertheless cognitively noisy and needs stronger explanation, source evidence, and a dismiss/confirm workflow.

**Pilot IT administrator:** “I hammered Refresh. Why did that produce 32 inventory reads and therefore 32 audit writes? Where is client-side deduplication, caching, backoff, and server-side rate limiting?”

**Product answer:** The button disables during an individual request, which blocked some clicks, but reload and repeated cycles still caused substantial request and audit churn. No user-visible cooldown or rate-limit response was observed.

**Pilot IT administrator:** “I went offline. The app told me, ‘Could not reach the API. Is the backend running?’ I am a customer, not your developer. It recovered after I reconnected and clicked Refresh, but there is no offline banner, retry timer, or ‘data as of’ marker.”

**Product answer:** Agreed. The recovery path works; the language and stale-data handling do not meet production expectations.

**Pilot employee:** “I refreshed and my credential survived because the full tenant ID and API key were in local storage. If another script runs in this origin or I use a shared workstation, that key is exposed. Who is recorded as the human actor?”

**Product answer:** The password field masks the key visually, but the complete value is still retrievable from browser storage. Audit records identify the tenant API identity, not a named employee. This must change before production.

**Pilot manager:** “I assessed ChatGPT as general productivity and its AI Act tier changed to Minimal. Where is the reviewer, second approval, effective date, policy version, re-assessment reminder, and evidence?”

**Product answer:** The write request captures assessor text and notes, but it has no maker-checker control or review lifecycle. More seriously, after the inventory refreshed, the row showed the resulting Minimal tier while the expanded assessment form returned blank. The existing tags, assessor, and notes were not presented back to the user. The UI also permits mutually contradictory tags without preventing or explaining conflicting combinations.

**Pilot user:** “I expected my selected tab, filter, sort, and open row to survive a reload. They all reset. I also clicked local AI and got ‘local-LLM enrichment is not enabled on this deployment.’ Why show a dead action?”

**Product answer:** Both behaviors were confirmed. Disabled capabilities should be hidden or visibly disabled with deployment guidance; useful view state should be represented in the URL or stored as user preference.

### Month-pilot verdict

Northstar would not renew this as a standalone governance product in its present form. It might retain it as an internal discovery service feeding another system. The pilot's issue is not that the UI crashes—it did not. The issue is that the product reliably displays a narrow dataset while leaving the customer to construct identity, governance, evidence, workflow, and operations around it.

## Prioritized findings

| Priority | Finding | Evidence and consequence | Required outcome |
|---|---|---|---|
| P0 | False connected state | Invalid UUID/key displayed as “Connected” while API returned invalid/revoked key. | Show Connected only after authenticated tenant validation and IdP health verification; otherwise show precise staged states. |
| P0 | Full API key in local storage | Playwright read the complete stored credential after reload; the edit field repopulated all 43 characters. | Replace shared API-key browser auth with named-user SSO and secure, short-lived sessions; never persist bearer secrets in local storage. |
| P0 | No roles or named accountability | One tenant API key can read inventory and perform writes; audit actor is tenant-level. | Implement named identities, least-privilege RBAC, separation of duties, and human-attributable audit events. |
| P0 | Compliance gate is presence-only | “No consultation recorded” still unlocks scanning; no delivery evidence or independent approval exists. | Make policy explicit and configurable; require the necessary approvals/evidence when consultation is required; retain immutable versions. |
| P0 | Discovery can be misunderstood as complete usage detection | Data is OAuth-grant inventory, not browser activity, personal-account use, feature use, or prompt activity. | Put coverage, blind spots, source, and confidence next to every headline and export. |
| P1 | Onboarding is operator-led CLI work | Tenant, API key, and IdP secrets cannot be provisioned or validated in the app. | Build an auditable setup wizard with permission explanation, connection test, readiness gates, rotation, and rollback. |
| P1 | No operational scan lifecycle | No history, progress, last success, comparison, cancellation, retry, or stale marker. | Implement a durable job model and operational status page. |
| P1 | Dashboard is not a governance workflow | No owner, decision, exception, due date, evidence, comments, notification, or export. | Add a finding lifecycle or explicitly position and integrate the app as a discovery-only component. |
| P1 | Risk headline combines unlike dimensions | “High risk” merges vendor, permission, and use-case signals. | Break out the dimensions, define the roll-up, and let users drill into the reason. |
| P1 | Grant semantics are overstated | “Users” and “Last seen” sound like observed usage; they are aggregate grant holders and scan observation time. | Rename labels and expose source/collection timestamps. |
| P1 | Refresh churn creates API and audit-write load | Stress journey produced 32 inventory GETs; every inventory read commits an audit record. | Coalesce requests, cache safely, add backoff/rate limits, and reassess whether every refresh needs a synchronous audit DB write. |
| P1 | Catalogue evidence is not visible | Vendor risk/residency appears without visible source, version, confidence, or review date. | Attach provenance and freshness to each claim and provide an owner/review workflow. |
| P1 | Saved assessment evidence disappears from the form | After saving, the tier updated to Minimal but reopening showed empty tags, assessor, and notes, making review and safe editing impossible. | Load and display the current assessment, its version/history, assessor, timestamp, notes, and approval state before allowing changes. |
| P2 | Customer-facing errors use developer language | Offline error asks whether “the backend” is running; disabled enrichment exposes a dead action. | Use actionable customer language, status identifiers, retry behavior, and deployment-aware feature flags. |
| P2 | View state resets on reload | Selected tab, filter, sort, and open details reset. | Persist useful state in URL or user preferences. |
| P2 | Assessment controls allow ambiguity | Multiple conflicting use-case tags can be selected; no second review or expiry exists. | Define combination rules, explain dominance, and add approval/review lifecycle. |

## Tough acceptance test guidelines

These are release gates, not aspirational test ideas.

### Identity and tenant isolation

- Prove SSO, MFA inheritance, session expiry, logout, key rotation, disabled-user revocation, and role changes without browser restart.
- Attempt every endpoint with the wrong tenant, wrong role, expired session, revoked session, malformed UUID, replayed token, and simultaneous sessions.
- Verify that no bearer credential exists in local storage, URLs, analytics, browser history, screenshots, client logs, or error reports.
- Run an automated tenant-isolation suite across at least 100 generated tenants and all read/write endpoints.

### Onboarding and legal readiness

- Start with a manager who has no technical vocabulary. They must understand purpose, coverage, limitations, legal responsibilities, and next owner without vendor narration.
- Block scanning until the tenant's configured approval policy is satisfied. Test missing evidence, withdrawn approval, expired approval, updated notice text, and disagreement between approvers.
- Record immutable versions and prove who approved what, when, under which policy version.
- Have an employee representative review the notice and data-flow explanation; require comprehension testing, not merely a checkbox.

### Identity-provider connection

- Test minimum permissions, one permission missing, excess permissions, expired secret, wrong admin subject, revoked consent, disabled service principal, regional outage, HTTP 429, pagination drift, and a token expiring mid-scan.
- The setup test must report which check failed without revealing secrets and must prescribe a safe recovery.
- Verify that a failed or partial scan never replaces the last known-good inventory without an unmistakable stale/partial warning.

### Scale, concurrency, and abuse

- Test 100,000 applications/grants and realistic department distributions; publish p50/p95 scan and page-load targets.
- Issue 100 simultaneous Refresh requests, 20 simultaneous scan triggers, reload during scan, two administrators triggering together, and a process restart at every pipeline phase.
- Verify bounded retries, idempotent results, no duplicate findings, no stuck “running” state, no audit-log loss, and predictable rate-limit responses.
- Run a 24-hour browser soak that changes network state, resumes a sleeping laptop, crosses token expiry, and switches accounts.

### Data quality and governance

- Measure catalogue precision/recall against a labeled sample. Treat fuzzy matches as hypotheses and test misleading names, typos, renamed vendors, and malicious lookalikes.
- Display source, retrieval date, applicable product/tier/region, and review owner for residency and vendor-risk assertions.
- Test stale grants, duplicate OAuth clients, tenant-specific enterprise editions, personal accounts, non-OAuth use, and AI features embedded inside non-AI products.
- Every executive number must be reproducible from drill-down rows and must state its denominator and definition.

### Accessibility and usability

- Meet WCAG 2.2 AA with automated checks plus keyboard-only and screen-reader testing.
- Test 200% and 400% zoom, narrow mobile, high contrast, reduced motion, long Norwegian names, locale dates, and error focus management.
- Run five unmoderated onboarding sessions per role. Success means the participant completes their task without vendor explanation and can accurately state what the result does **not** prove.

### Recovery, audit, and evidence

- Prove backup restore, point-in-time recovery, audit export, tamper detection, retention/deletion, tenant offboarding, and cryptographic erasure.
- Test outage recovery with explicit “data as of” timestamps and last-known-good behavior.
- Export a board report and an auditor evidence pack from the same underlying records; reconcile every count.

## Suggested product sequence

**Before any production pilot:** fix authenticated connection state, remove browser-stored API keys, add named-user identity/RBAC, make the consultation policy enforceable, and place the discovery-boundary warning beside the dashboard headline.

**Before enterprise procurement:** add the setup wizard, connection health and rotation, scan lifecycle/history, evidence provenance, roles, actionable findings, exports, and operational documentation.

**Before claiming a governance platform:** add trend, ownership, approvals, exceptions, integrations, policy lifecycle, supplier evidence, and verified scale/recovery targets.

## Positive findings worth preserving

- Scan gating is enforced by the API when no notice record exists, not only by the button.
- Unknown matches remain advisory and do not silently alter classification.
- Scope reasons are concrete and understandable in expanded rows.
- Vendor risk, permission risk, and use-case risk are modeled separately at row level.
- Department counts respect the k-anonymity design in the tested pipeline.
- The browser recovered from an offline period after reconnection and refresh.
- Known/unknown tabs support arrow-key navigation; sorting exposes `aria-sort`; the tested mobile viewport had no document-level horizontal overflow.
- The production frontend build completed successfully.

Those foundations are valuable. The next release should spend less effort adding another classifier and more effort making identity, truthfulness, evidence, and operational ownership boringly reliable.
