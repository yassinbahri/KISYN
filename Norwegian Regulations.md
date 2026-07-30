# Regulatory, Legal & Compliance Reference for a Privacy-Preserving "Shadow AI Discovery" SaaS in Norway

## TL;DR
- **You are almost certainly a data processor (databehandler), not a controller**, for your customers' identity/OAuth-grant data — so your single most important legal instrument is a GDPR Article 28 Data Processing Agreement (databehandleravtale) with every customer, and your product's privacy-by-design (aggregate-only, EEA-hosted, agentless, no content) is your strongest defensive asset. Operating as a processor without a signed DPA is itself an independently sanctionable breach (up to EUR 10 million or 2% of global turnover under Art. 83(4)).
- **Your product will very often trigger a DPIA obligation for your customers** because it constitutes "systematisk monitorering av ansatte" (item 5 on Datatilsynet's mandatory-DPIA list) and is a workplace kontrolltiltak under arbeidsmiljøloven chapter 9 — so you should ship a DPIA support pack and a kontrolltiltak documentation kit, and design the tool so it enables lawful use (aggregate output, no per-user surveillance) rather than unlawful covert monitoring.
- **The AI Act / KI-loven is in flux**: it is in force in the EU (Regulation (EU) 2024/1689) but not yet in Norway; Norwegian entry is targeted for late summer 2026 (draft on consultation to 30 September 2025) but delayed by EEA-incorporation negotiations, with Nkom as coordinating market-surveillance authority and national contact point. Your tool is a compliance-inventory SaaS and is very unlikely to be high-risk itself, but you must not overclaim "AI Act compliance" (a markedsføringsloven and reputational risk). Get a Norwegian technology lawyer to review before launch.

## Key Findings

**1. Your role.** For the OAuth-grant/identity data you read from a customer's Google Workspace or Entra ID tenant, the customer determines purpose and means; you act on their instructions. That makes you a **databehandler (processor)** and the customer the **behandlingsansvarlig (controller)**. This triggers a mandatory written Article 28 DPA. Your design (transient in-memory identifiers, no persisted per-user records) minimises but does not eliminate the data-protection footprint — identifiers used for counting are still personal data while in memory.

**2. DPIA is likely mandatory for your customers.** Datatilsynet's EDPB-approved list of processing that always requires a DPIA includes item 5, "Behandling av personopplysninger for systematisk monitorering av ansatte," with the example "overvåking av ansattes internettaktivitet, elektroniske kommunikasjon." Reading which third-party AI apps employees have connected is monitoring of employee electronic activity, so expect most customers to owe a DPIA.

**3. Workplace-privacy law is your sharpest liability.** Any customer use of your tool is a kontrolltiltak under arbeidsmiljøloven §§ 9-1 and 9-2, requiring an objective/proportionate justification, prior discussion with tillitsvalgte, and information to employees.

**4. AI Act / KI-loven.** In force in the EU since 1 August 2024; Norwegian implementation via the EEA through "KI-loven," targeted late summer 2026, currently delayed. Nkom is the coordinating authority. Risk tiers: unacceptable/high/limited/minimal; your tool likely sits at minimal or limited risk.

**5. Data residency.** Schrems II governs. EEA hosting is the safe baseline; US CLOUD Act exposure is the key residual risk if you use US-owned cloud providers even with EEA regions.

**6. Public-sector sales.** Procurement rules (anskaffelsesloven/-forskriften), thresholds, SSA standard contracts, DPIA support, and universal design (WCAG 2.1 AA / EN 301 549) all apply.

**7. Company/tax.** MVA registration at NOK 50,000 rolling 12-month turnover; SaaS is standard-rated at 25%; bookkeeping under bokføringsloven; strong liability case for forming an AS before taking paying customers.

**8. Other law.** Åpenhetsloven applies only to large undertakings (you are out of scope); markedsføringsloven documentation duty for compliance claims; breach notification within 72 hours.

## Details

### 1. Data protection: GDPR and personopplysningsloven

**Law and authority.** The GDPR (personvernforordningen) applies in Norway through **personopplysningsloven** (LOV-2018-06-15-38), which incorporates the Regulation via the EEA Agreement. The supervisory authority is **Datatilsynet**.

**Controller vs processor (behandlingsansvarlig vs databehandler).** Datatilsynet's guidance is explicit: "Den behandlingsansvarlige bestemmer over personopplysningene, mens databehandleren opptrer på vegne av den behandlingsansvarlige." Because your customer decides to inventory its AI usage and instructs you to read its IdP, **you are the databehandler and the customer is the behandlingsansvarlig** — the standard SaaS position.

**DPA (databehandleravtale) — mandatory and content-regulated.** Under GDPR Article 28(3) a written (electronic acceptable) binding agreement is mandatory whenever a third party processes personal data on the controller's behalf. Missing or deficient DPAs are an independent, sanctionable breach (up to EUR 10 million or 2% of global turnover under Art. 83(4)). The DPA must as a minimum specify: subject-matter, duration, nature and purpose of processing, types of personal data and categories of data subjects, and controller rights/obligations, plus Article 28 clauses on: processing only on documented instructions; confidentiality/taushetsplikt; Article 32 security measures; sub-processor conditions and controller authorisation; assistance with data-subject rights; assistance with Articles 32–36 (security, breach, DPIA); deletion/return at end; and audit/inspection rights. A sub-processor (e.g., your EEA cloud host) must be bound by equivalent terms, and you remain fully liable to the controller for the sub-processor.

**Legal basis (behandlingsgrunnlag).** As processor you do not need your own Article 6 basis; the controller must have one for the monitoring. The realistic basis is **legitimate interest / berettiget interesse (Article 6(1)(f))** via a documented three-step interesseavveining (legitimate interest → necessity → balancing), which Datatilsynet says must be documented before processing starts. Crucially, Datatilsynet's position is that **public bodies (kommuner) cannot rely on legitimate interest** for their public-task processing — kommuner will typically need to anchor the processing in their task/legal basis. Provide customers with template balancing-test language, but the controller must complete and own it. Consent is generally a poor basis in the employment context because of the power imbalance.

**DPIA (vurdering av personvernkonsekvenser).** GDPR Article 35 requires a DPIA where processing is likely to result in high risk. Datatilsynet's EDPB-approved list of processing that **always** requires a DPIA (published at datatilsynet.no/.../nar-ma-man-gjennomfore-en-vurdering-av-personvernkonsekvenser/) contains 14 items; item 5 is verbatim **"Behandling av personopplysninger for systematisk monitorering av ansatte"** — example: "overvåking av ansattes internettaktivitet, elektroniske kommunikasjon og kameraovervåking." Datatilsynet's workplace checklist reiterates a DPIA is "påbudt dersom virksomheten systematisk monitorererer ansatte." **Conclusion: your product will frequently push customers into mandatory-DPIA territory.** Your aggregate-only, no-content, no-per-user-persistence design materially reduces the residual risk in that DPIA and is a selling point — but it does not remove the customer's duty to perform one. Provide a pre-filled DPIA support pack.

Datatilsynet guidance: DPIA veiledning (datatilsynet.no/.../vurdering-av-personvernkonsekvenser/), the DPIA checklist PDF (datatilsynet.no/contentassets/.../sjekkliste-for-dpiafaser.pdf), the controller/processor guidance (datatilsynet.no/.../databehandleravtale/behandlingsansvarlig-og-databehandler/), and the legitimate-interest guidance (datatilsynet.no/.../nodvendig-for-a-ivareta-legitime-interesser---interesseavveiing/).

### 2. Employee monitoring / workplace privacy

**Law and authority.** **Arbeidsmiljøloven** (LOV-2005-06-17-62) chapter 9: § 9-1 sets the substantive conditions for kontrolltiltak (objective/saklig justification grounded in the undertaking's circumstances; not a disproportionate burden on employees); § 9-2 requires the employer, before implementing a control measure, to discuss need/design/implementation with tillitsvalgte, to inform affected employees, and to evaluate the measures regularly. § 9-5 authorises the **forskrift om arbeidsgivers innsyn i e-postkasse og annet elektronisk lagret materiale** (the "e-postforskrift"). Enforcement: **Datatilsynet** (privacy) and **Arbeidstilsynet** (working-environment aspects).

**How the rules bite for your customers.** Datatilsynet and LO-advokatene both stress that monitoring should only be used where there is a genuine, objective and necessary need, alternatives have been considered, and it is not a disproportionate intrusion. Your tool is a kontrolltiltak; a customer that switches it on without (a) an objective justification, (b) prior drøfting with tillitsvalgte, and (c) employee information risks an unlawful-surveillance finding.

**How to design and document the tool to support lawful use.** Your design choices already point the right way and should be documented and marketed as such: agentless (nothing on employee devices), read-only, **no message/file content**, **aggregate organisation-level output only**, no persisted per-user records (identifiers used only transiently in memory for counting), EEA processing. This keeps you out of the e-postforskrift's strict content-innsyn regime (which is triggered by access to an individual's mailbox content) and supports a proportionality finding. Ship: (i) a "lawful-use guide" telling customers to run the § 9-2 drøfting and issue employee information before onboarding; (ii) template employee-information text; (iii) an explicit statement that the tool must not be used for covert or individualised surveillance. Reference documents: Datatilsynet's "overvåking i arbeidslivet" pages and the tripartite guide "Kontroll og overvåking i arbeidslivet" (Arbeidstilsynet/Datatilsynet/Petroleumstilsynet).

### 3. EU AI Act / KI-loven

**Status (in flux — flag clearly).** The AI Act, **Regulation (EU) 2024/1689**, entered into force in the EU on **1 August 2024** with staggered application: prohibitions from **2 February 2025**; general-purpose AI (GPAI) and governance obligations from **2 August 2025**; and high-risk obligations, the Article 50 transparency rules and regulatory sandboxes from **2 August 2026** (per Nkom's timeline), with certain embedded high-risk product rules phased to 2027. In Norway the Regulation is **not yet in force**: it must be incorporated into the EEA Agreement and implemented through a dedicated Norwegian **KI-loven** by incorporation. A draft was on public consultation with a deadline of **30 September 2025**; the Government targets entry into force **late summer 2026 ("sensommeren 2026")**, but Nkom and commentators note EEA-incorporation negotiations (Norway/Iceland/Liechtenstein–EU) have pushed the timeline, so the exact Norwegian date is uncertain. **A Norwegian undertaking cannot be subjected to KI-loven obligations before the Norwegian law enters into force**, even though EU prohibitions already apply in the EU.

**Authority.** The Government has decided that **Nkom (Nasjonal kommunikasjonsmyndighet)** will be the **coordinating market-surveillance authority and national contact point**; sector regulators keep their roles (e.g., Datatilsynet for data protection, Statens legemiddelverk for medical devices). **Norsk Akkreditering** is designated under Article 28. **KI-Norge** is being established as a national arena, and a regulatory KI-sandkasse is run with Digdir and Datatilsynet.

**Framework and roles.** Four risk tiers: unacceptable (prohibited), high, limited (transparency), minimal. Actor roles: leverandør (provider), idriftsetter/"deployer" (user), importør, distributør, etc. Article 50 imposes transparency/marking duties on providers and deployers of certain systems (AI that interacts with people, generative content, deepfakes). Article 4 (from Aug 2025 in the EU) imposes AI-literacy duties on all who use AI systems.

**What this means for your product specifically.** Your tool is a compliance-inventory/discovery SaaS. Whether it is a "KI-system" under Article 3(1) depends on whether it uses AI techniques (e.g., ML-based classification/matching); a deterministic catalogue-matching engine may fall outside the definition entirely. Even if it is an AI system, it is not used in an Annex III high-risk domain and would most plausibly sit at **minimal or limited risk**. Two cautions: (i) if any generative or interactive AI feature exists, honour Article 50 transparency/marking; (ii) **do not overclaim** — you are a tool that *helps* organisations build an AI inventory and risk classification; you must not market it as making the customer "AI Act compliant," because (a) that is a factual claim you must be able to document under markedsføringsloven, and (b) legal compliance rests with the customer as deployer. Position the product as decision-support/inventory, not a legal guarantee.

Reference: Nkom's KI pages (nkom.no/ki), including "KI-loven i et nøtteskall," "Hvem må følge KI-loven," "Risikokategoriene," and "Hvem skal håndheve KI-forordningen i Norge."

### 4. Data residency and international transfers

**Law.** GDPR Chapter V; the CJEU's **Schrems II** judgment (C-311/18, 16 July 2020) invalidated Privacy Shield and confirmed that SCCs require a case-by-case assessment plus supplementary measures where third-country law (e.g., US FISA 702 / CLOUD Act access) undermines protection. The EU-US Data Privacy Framework (adequacy from July 2023) now provides a route for certified US importers, but the underlying surveillance-law concerns remain contested.

**Norwegian expectations.** Datatilsynet's guidance ("Personopplysninger utelukkende behandlet i EØS") states the starting point: processing within the EEA (e.g., a cloud service with EEA servers) generally means you do **not** have to apply third-country transfer rules — "utgangspunktet er at dere ikke trenger å forholde dere til reglene om overføring ... Dette utgangspunktet har imidlertid flere unntak." The critical exception: an EEA-hosted service run by a provider subject to problematic third-country law (a US-owned hyperscaler) may still be compelled to disclose data, so supplementary/technical measures (encryption with EEA-held keys, etc.) may be required. Digdir/DFØ's post-Schrems II cloud guidance for the public sector takes a pragmatic line ("Bruk av skytjenester med region i EU/EØS innebærer ikke en overføring ... så lenge dataflyten skjer internt i EU/EØS"), but Datatilsynet has publicly flagged differing views on certain points (the two bodies met on 27 September 2022 to reconcile this).

**What to put in place / document for this product.**
- Keep to your design: all processing and storage in the EEA; document the region and data-flow map.
- Prefer an EU-headquartered/EU-controlled cloud provider, or implement strong technical measures (encryption, key management in the EEA) if you use a US-owned provider's EEA region.
- Maintain a transfer register; if any transfer occurs, use the 2021 SCCs plus a documented Transfer Impact Assessment (TIA) per EDPB recommendations.
- Reflect residency commitments contractually in your DPA and offer them as a differentiator for kommune customers.

### 5. Public-sector sales / procurement

**Law and authority.** **Lov om offentlige anskaffelser** and **anskaffelsesforskriften (FOA)**; guidance from **DFØ / Anskaffelser.no**. Note the 2026 changes: Stortinget adopted (5 February 2026, in force 1 July 2026) a rise in the procurement law's entry threshold (innslagspunkt) from NOK 100,000 to **NOK 500,000 excl. VAT** — "I forskrift om offentlige anskaffelser settes innslagspunktet til 500 000 kroner eksklusive merverdiavgift" — with purchases below that falling entirely outside the rules. The **national threshold remains NOK 1.3 million** (above which Doffin publication applies, part II). EEA thresholds were adjusted for 2026–2027 (for municipalities' goods/services contracts commonly cited around NOK 2.5 million from 21 April 2026). Below the national threshold, purchases must still be on "markedsmessige vilkår."

**What a small vendor must be ready for.**
- **SSA / Statens standardavtaler (DFØ, on anskaffelser.no).** These are the de facto standard IT contracts, used by state, kommuner and helseforetak. FOA § 19-1 pushes public buyers to use balanced standard contracts. In the 2024/2026 SSA versions the **databehandleravtale is a dedicated annex (bilag)** with a template and checklist. Expect to sign an SSA variant (e.g., SSA-Sky for cloud/SaaS) with the DPA annex; SSAs allocate significant liability to the vendor, so read carefully.
- **Security requirements**: buyers will require an information-security management system, often ISO/IEC 27001 certification or equivalent, and alignment with NSM grunnprinsipper (see §6).
- **DPA and DPIA support**: kommuner must complete DPIAs and will demand your data-flow documentation, sub-processor list, residency commitments and Art. 28 terms.
- **Universal design (universell utforming)**: the **forskrift om universell utforming av IKT-løsninger** under likestillings- og diskrimineringsloven requires web solutions to meet **WCAG 2.1 level A and AA** (via harmonised standard **EN 301 549**), enforced by **Tilsynet for universell utforming av IKT (uutilsynet.no)**. Public-sector customers must also meet the Web Accessibility Directive (WAD), including intranets/extranets and an accessibility statement (tilgjengelighetserklæring). Your customer-facing web application must be WCAG 2.1 AA conformant and you should supply a conformance statement. WCAG 2.2 and a revised EN 301 549 are expected (2026) but WCAG 2.1 A/AA is the current Norwegian legal baseline. Private-sector-facing solutions are covered for websites/apps aimed at the general public, though intranet/extranet obligations differ between public and private sector.

### 6. Information security and certifications

**What is legally required vs commercially expected.** GDPR Article 32 (security of processing) is the legal baseline and applies to you as processor; personopplysningsloven and the DPA operationalise it. There is no general legal requirement to hold ISO 27001 unless a contract (SSA, kommune tender) demands it. **Commercially**, for B2B and especially public-sector sales, the realistic expectations are:
- **ISO/IEC 27001** (information-security management system) — the most widely requested certification; DFØ guidance and public buyers routinely require "et etablert styringssystem for informasjonssikkerhet og sertifisering ... for eksempel ISO/IEC 27001." This is the single most valuable trust/procurement asset for you.
- **SOC 2** — common expectation from larger/private buyers and useful for credibility, though less "official" in Norway than ISO 27001.
- **ISO/IEC 27701** (privacy information management, extends 27001) — increasingly requested where personal data is central; a natural complement given your processing.
- **NSM grunnprinsipper for IKT-sikkerhet (v2.1)** — the national baseline set of ICT-security principles from **Nasjonal sikkerhetsmyndighet (NSM)**; not itself a certification and not mandatory for you unless under sikkerhetsloven, but public buyers point to it and it maps to ISO 27001/27002. Adopt it as your control framework.
- **Normen (Norm for informasjonssikkerhet og personvern i helse- og omsorgssektoren)** — if you ever sell to health-sector customers, Normen's "skal-krav" become contractually binding through the sector; it maps to ISO 27001/27002 and NSM grunnprinsipper. Treat this as a later-stage requirement, not a launch requirement.

Practical takeaway: start by implementing NSM grunnprinsipper and an ISMS aligned to ISO 27001, then pursue ISO 27001 certification once revenue supports it; it will unblock most procurement.

### 7. Company, tax and accounting obligations

**Entity choice — ENK vs AS.** As an **enkeltpersonforetak (ENK)** you have **unlimited personal liability** — you and the business are the same legal person, so a data-breach claim or contractual liability can reach your personal assets (home, savings). An **aksjeselskap (AS)** is a separate legal person with **limited liability** (you risk the share capital, min. NOK 30,000), subject to normal exceptions (personal guarantees; director liability for gross breaches). **For a SaaS that reads customer identity data and signs processor liability under Art. 82 and SSA terms, the liability exposure strongly favours forming an AS before you take on paying B2B/public customers.** An AS also looks more credible to kommuner and enterprise buyers and eases investor entry. Converting an ENK to AS is treated as a realisation/transfer of the business.

**VAT / MVA.** You must register in the Merverdiavgiftsregisteret once MVA-liable (net) turnover exceeds **NOK 50,000 over any rolling 12-month period** (not calendar year) — per Skatteetaten's Merverdiavgiftshåndbok and mval. § 2-1: registration "fra og med det tidspunkt den avgiftspliktige omsetning ... overstiger 50 000 kroner i en periode på tolv måneder." SaaS is a taxable service at the **standard 25% rate**. Sales to Norwegian business customers are invoiced with 25% MVA once registered; do not add MVA before registration is approved. Register via Samordnet registermelding in Altinn; forhåndsregistrering is possible if you have bought ≥ NOK 250,000 of start-up goods/services. Cross-border B2B digital-service rules differ (reverse charge for foreign B2B customers) — take advice if you sell outside Norway.

**Bookkeeping (bokføringsloven, LOV-2004-11-19-73).** You are bokføringspliktig. Primary accounting records must be kept in Norway (electronic records may be stored elsewhere in the EEA/UK/Switzerland on conditions) and retained **5 years** after year-end for primary documentation (some categories 3.5 years; certain sector documents 10 years). An AS additionally has annual-accounts (årsregnskap) and reporting duties to Brønnøysund; audit duty depends on size thresholds.

**Registration/administration.** ENK and AS are registered via Brønnøysundregistrene / Altinn; an AS requires stiftelsesdokument, vedtekter and aksjekapital.

### 8. Other relevant Norwegian law

**Åpenhetsloven (LOV-2021-06-18-99).** Applies only to "større virksomheter" — undertakings of public interest under regnskapsloven § 1-5, or that exceed at least two of three thresholds: salgsinntekt NOK 70 million, balansesum NOK 35 million, gjennomsnittlig 50 årsverk (over two consecutive years). **As an ENK or small AS you are almost certainly out of scope** and owe no due-diligence/redegjørelse duty. But note the indirect effect: large customers subject to the Act may send you aktsomhetsvurdering questionnaires about your supply chain, so be ready to answer. Enforcement: Forbrukertilsynet.

**Markedsføringsloven (Marketing Control Act).** Section 3 imposes a **documentation duty**: all factual claims in marketing must be substantiated and the documentation ready before use; §§ 6–8 prohibit unfair/misleading practices, including misleading omissions. This applies to B2B and to your own website/social channels. Enforcement: **Forbrukertilsynet** (Markedsrådet on appeal). **Direct application to you: do not claim your tool makes customers "AI Act compliant," "GDPR compliant," or "fully secure" unless you can document it.** Frame benefits precisely (e.g., "helps you build an AI inventory and risk classification") and avoid unqualified superlatives.

**E-commerce / terms.** You need clear Terms of Service / subscription terms, a privacy policy (personvernerklæring), and, since you sell B2B, standard commercial contract terms; the ehandelsloven and avtaleloven govern online contracting. Provide statutory business-identification information (org.nr., contact details).

**Breach notification.** As processor you must notify the controller **without undue delay** on becoming aware of a personal-data breach (GDPR Art. 33(2)); the controller must notify Datatilsynet **within 72 hours** unless the breach is unlikely to result in risk (Art. 33(1)), and notify data subjects if high risk (Art. 34). Datatilsynet enforces this strictly: it fined **Argon Medical Devices NOK 2.5 million on 16 March 2023** for reporting a breach 67 days late (the fine was noted as "cirka 2,5 prosent av maksimalt gebyr ... og 0,1 prosent av Argon sin omsetning," and Personvernnemnda later reduced it to NOK 1.5 million because of long case-handling time). Build breach-detection, internal logging of all incidents, and a stepwise-notification runbook; note Datatilsynet's Altinn reporting form (routing updated from 1 June 2026).

### 9. Practical "don't get burned" checklist

**Documents to prepare before launch:**
- **DPA template (databehandleravtale)** with full Article 28(3) content, sub-processor list and flow-down, EEA-residency clause, audit rights, breach-assistance and deletion terms. (Also prepare to sign customers' own DPAs / the SSA DPA annex.)
- **Privacy policy / personvernerklæring** for your own site and for the service.
- **Records of processing / protokoll over behandlingsaktiviteter** under GDPR Article 30 — you owe an Art. 30(2) processor record; customers owe the Art. 30(1) controller record.
- **DPIA support pack** for customers: pre-filled description of processing, data-flow diagram, the aggregate-only/no-content/no-persistence design facts, residual-risk analysis, and template legitimate-interest balancing test.
- **Kontrolltiltak lawful-use kit**: guidance that customers must run the § 9-2 drøfting with tillitsvalgte and inform employees; template employee-information notice; explicit "no covert/individual surveillance" statement.
- **Information-security policy / ISMS** aligned to NSM grunnprinsipper and ISO/IEC 27001; sub-processor register; incident-response and 72-hour breach runbook.
- **Terms of Service / subscription terms**; accessibility (WCAG 2.1 AA) conformance statement for the web app.
- **AI-classification methodology doc** explaining how you classify AI services (so your risk labels are defensible and not misleading).

**Specific legal risks that could "be used against" this product, and mitigations:**
1. **Facilitating unlawful employee surveillance.** *Mitigation:* aggregate-only output; no content; no per-user persistence; mandatory lawful-use guidance; refuse features that would enable covert per-employee tracking; document proportionality.
2. **Acting as processor without a DPA.** *Mitigation:* no onboarding without a signed DPA; make DPA execution a gating step in sign-up.
3. **Overclaiming AI Act / GDPR "compliance."** *Mitigation:* markedsføringsloven-safe copy; position as inventory/decision-support; documentation file for every factual marketing claim.
4. **Unlawful international transfer / CLOUD Act exposure.** *Mitigation:* EEA-only processing; EU-controlled host or strong encryption with EEA key control; transfer register + TIA if ever needed; SCCs where applicable.
5. **DPIA / accountability gaps at customers rebounding on you.** *Mitigation:* ship the DPIA pack and Art. 30 records; make privacy-by-design demonstrable.
6. **Personal liability while an ENK.** *Mitigation:* form an AS before taking paying customers; obtain professional/cyber liability insurance.
7. **Security-breach mishandling.** *Mitigation:* detection, logging, and the 72-hour stepwise notification runbook; prompt controller notification.
8. **Universal-design non-conformance blocking public tenders.** *Mitigation:* build to WCAG 2.1 AA and keep a conformance statement.

## Recommendations

**Stage 0 — before first paying customer (now):**
- Form an **AS** (limited liability) given the sensitivity and processor liability. Benchmark to change: a purely free pilot with no signed liability may hold as ENK short-term, but any paid B2B/public contract should trigger the AS.
- Finalise the **DPA template, Art. 30 processor record, privacy policy, ToS**, and an **information-security policy** mapped to NSM grunnprinsipper.
- Lock in **EEA-only hosting** and document the data-flow and residency posture.
- Have a **Norwegian technology/privacy lawyer** review the DPA, ToS, marketing claims and workplace-monitoring positioning. This is not optional given the surveillance-facilitation risk.

**Stage 1 — go-to-market (first 20–500-employee private customers):**
- Ship the **DPIA support pack** and **kontrolltiltak lawful-use kit** as standard onboarding artefacts.
- Register for **MVA** as soon as you cross NOK 50,000 rolling turnover; engage a regnskapsfører.
- Gate onboarding on a **signed DPA**.
- Scrub all marketing of unqualified "compliance"/"secure" claims; keep a documentation file per claim.

**Stage 2 — public-sector (kommuner):**
- Prepare to contract on **SSA (e.g., SSA-Sky)** with the DPA annex; expect ISO 27001 and NSM-grunnprinsipper questions.
- Ensure **WCAG 2.1 AA** conformance and an accessibility statement.
- Offer explicit **EEA-residency** and sub-processor transparency.
- Benchmark to change strategy: if a tender demands ISO 27001 certification, prioritise certification; if health-sector buyers appear, add **Normen** conformance and, if biometric/health data ever enters scope, revisit the DPIA and possibly prior consultation (forhåndsdrøfting) with Datatilsynet.

**Stage 3 — scale / AI Act go-live:**
- Track the **KI-loven** timeline (targeted late summer 2026, in flux). When it applies, confirm your tool's role (likely minimal/limited risk) and honour Article 50 transparency for any generative/interactive features.
- Pursue **ISO/IEC 27001** (and 27701) certification to unblock enterprise and public procurement.

## Caveats
- **This is a research reference, not legal advice.** Norwegian law here is unusually dynamic — the KI-loven is not yet in force and its exact Norwegian entry date and adaptations are unsettled; procurement thresholds change (the 1 July 2026 innslagspunkt rise to NOK 500,000 and the 21 April 2026 EEA-threshold adjustments); and Datatilsynet vs Digdir/DFØ hold somewhat different views on EEA cloud/transfer analysis. **Engage a Norwegian lawyer to review before launch**, particularly on the DPA, workplace-monitoring positioning, marketing claims and entity structure.
- Some threshold and rate figures (EEA procurement thresholds, MVA specifics for cross-border sales) should be re-verified at contract time against the primary sources (Lovdata, Skatteetaten, regjeringen.no) because they are periodically adjusted.
- Whether your tool is itself a "KI-system" under AI Act Article 3(1) depends on its actual technical implementation (ML vs deterministic matching); confirm this classification with counsel once the architecture is fixed.
- The controller/processor characterisation assumes customers define the purpose and you act only on instructions; if you begin using customer data for your own purposes (e.g., improving your catalogue with identifiable data), you could become a controller for that processing and would need your own legal basis.