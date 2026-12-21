# Product Requirements Document (PRD) — Version 2.0

## CognivueAI (Infera) — Universal Multimodal Intelligence Platform
**Hero Wedge:** Enterprise Legal & Compliance Contract Risk Review  

---

## 1. Document Control & Metadata

| Attribute | Details |
| :--- | :--- |
| **Document Version** | 2.0.0 |
| **Product Owner** | Senior Product Manager & AI Strategist |
| **Status** | Draft for Executive & Architecture Review |
| **Target Release** | v1.0 Enterprise Baseline |
| **Last Updated** | Current Baseline |
| **Technical Companion** | [Technical Design Document](file:///c:/Users/user/cognivueAI/docs/TECH_DESIGN.md) (`docs/TECH_DESIGN.md`) |

### Changelog
| Version | Date | Author | Summary of Changes |
| :--- | :--- | :--- | :--- |
| **1.0.0** | Initial | Engineering Team | Initial baseline PRD summarizing multimodal ingestion, cosmic UI, and experimental endpoints. |
| **2.0.0** | Current | Senior PM & AI Strategist | Complete strategic rewrite: established Legal & Compliance contract review as the primary hero wedge; replaced marketing claims with measurable AI quality targets; audited implemented vs. partial vs. planned capabilities; added competitive analysis, tiered NFRs, security compliance (GDPR/DPDP/SOC 2), detailed failure states, and phased roadmap. |

---

## 2. Executive Overview & Strategic Framing

### 2.1 Mission & Vision
**CognivueAI** (codename: **Infera**) transforms complex, unstructured enterprise contracts, regulatory filings, and multi-format operational documents into **structured, evidence-grounded intelligence**. 

While generic LLM chat interfaces generate unverifiable narrative summaries, CognivueAI provides **deterministic verification** for high-stakes decision-makers. It combines structure-aware multimodal parsing, hybrid lexical and vector retrieval, domain-specific analytical lenses, and an automated multi-agent deliberative council to surface contractual risks, financial exposures, and compliance obligations.

### 2.2 Primary Persona & Wedge: Legal & Compliance Counsel
To achieve product-market fit and defensibility, CognivueAI enters the enterprise via a targeted **wedge use case**: **High-Stakes Contract Risk & Compliance Auditing**.

Corporate legal departments and compliance teams review thousands of Master Services Agreements (MSAs), Statements of Work (SOWs), Vendor NDAs, and licensing agreements annually. Today, this process is manual, slow, and prone to oversight. By proving superior accuracy, exact clause citations, and automated liability detection in this wedge, CognivueAI earns enterprise trust before expanding into cross-departmental knowledge graphs and financial analytics.

---

## 3. Problem Statement & Workflow Economics

### 3.1 The Enterprise Problem
Corporate legal teams are overwhelmed by document volume. Commercial attorneys spend upwards of 60% of their billable or working hours on repetitive manual contract reviews. Key clauses—such as uncapped indemnification, non-standard governing laws, ambiguous IP assignments, and unilateral termination windows—are frequently buried across dozens of exhibits and schedules.

Missed clauses lead to catastrophic financial exposure, delayed deal cycles, and regulatory penalties. Existing general-purpose AI tools fail here because they suffer from hallucinations, fail to parse multi-column tables, lose context across long agreements, and cannot operate within strict on-premise data perimeters.

### 3.2 Workflow Economics: Today vs. With CognivueAI

The table below contrasts the baseline operational reality of reviewing an enterprise 60-page Master Services Agreement (MSA) containing multiple schedules and amendments:

| Workflow Metric | Baseline: Manual Legal Review | With CognivueAI (Hero Wedge) | Variance / Economic Impact |
| :--- | :--- | :--- | :--- |
| **Time per Agreement** | 3.5 to 5.0 hours *(assumption, validate)* | 20 to 35 minutes *(assumption, validate)* | **$\sim 85\%$ time reduction** *(assumption, validate)* |
| **Blended Cost per Review** | $525 – $875 per review (at $150–$175/hr blended in-house/outside counsel rate) *(assumption, validate)* | $65 – $95 per review (amortized software cost + 25 min human verification) *(assumption, validate)* | **$\sim 80\%$ cost reduction** *(assumption, validate)* |
| **High-Risk Clause Miss Rate** | 8% to 14% on non-standard indemnities & liability carve-outs *(assumption, validate)* | $< 2\%$ with automated Legal Lens & Auditor verification *(assumption, validate)* | **$4\times$ reduction in contract risk escape** *(assumption, validate)* |
| **Auditability & Traceability** | Manual highlighter notes, untracked redlines in email threads | 100% verified citation breadcrumbs linked directly to exact page and section | Complete audit trail for internal audit and external regulators |
| **Data Privacy Guarantee** | Documents uploaded to public commercial LLM web portals by frustrated employees | Air-gapped on-premise execution via local Ollama or private dedicated enterprise VPC | Zero data leakage; strict compliance with enterprise information barriers |

---

## 4. Product Goals & Explicit Non-Goals

### 4.1 Product Goals
1. **Deterministic Verification:** Every factual claim, extracted obligation, and risk score must link directly to an exact document chunk, page number, and section header.
2. **Dual-Tier Sovereignty:** Enable seamless execution on both high-throughput Cloud AI (Google Gemini 1.5/2.0) and air-gapped local hardware (Ollama with Llama 3.2, Mistral, Qwen 2.5) with zero data leaving the enterprise perimeter when configured locally.
3. **Structured Analytical Synthesis:** Provide pre-configured domain lenses (Legal Risk, Financial, Action Items) that translate unstructured text into actionable JSON schemas without requiring prompt engineering from users.
4. **Deliberative Risk Analysis:** Deliver a 3-agent Council Debate (Auditor, Strategist, Operator) that evaluates contract viability from multiple conflicting corporate perspectives.

### 4.2 Explicit Non-Goals
1. **Not an Automated Legal Advice Engine:** CognivueAI does not provide legal representation, nor does it replace the judgment of a licensed attorney. It is an assistive document intelligence and audit platform.
2. **Not a Full Contract Lifecycle Management (CLM) Suite:** v1 does not include electronic signature routing (DocuSign/Adobe Sign), contract authoring from scratch, or workflow milestone ticketing.
3. **Not an Unbounded Web Search Engine:** CognivueAI indexes and queries user-provided corpus documents only. It does not browse the live open internet to answer queries.
4. **No In-Place Redlining in MVP:** Automatic generation and export of redlined `.docx` track-changes contracts is deferred to v2.

---

## 5. Target Personas & Jobs-to-be-Done (JTBD)

### 5.1 Hero Persona: Legal & Compliance Counsel
- **Profile:** In-House Legal Counsel, Compliance Officer, Risk Manager.
- **Job-to-be-Done:** *"When I receive a third-party vendor agreement or partnership contract, I need to rapidly identify non-standard clauses, uncapped indemnities, and termination liabilities with verified page citations, so that our organization avoids unhedged legal exposure without slowing down commercial operations."*
- **Key Frustrations:** "I spend hours scanning repetitive text just to find whether the liability cap covers gross negligence or data breach."

### 5.2 Secondary Persona: Financial & Investment Analyst
- **Profile:** Private Equity Analyst, Corporate Development, Financial Auditor.
- **Job-to-be-Done:** *"When analyzing quarterly earnings, audit notes, and financial exhibits, I need to extract balance sheet tables and compare multi-quarter disclosures side-by-side, so that I can spot hidden variances and covenant risks."*

### 5.3 Secondary Persona: Corporate Strategist & Operations Lead
- **Profile:** Chief of Staff, VP Operations, Program Director.
- **Job-to-be-Done:** *"When evaluating cross-functional business proposals and vendor SOWs, I need a balanced assessment of operational hurdles, budget commitments, and implementation feasibility, so that leadership can make informed go/no-go decisions."*

### 5.4 Secondary Persona: Knowledge Worker & Technical Engineer
- **Profile:** Systems Architect, Enterprise Research Lead.
- **Job-to-be-Done:** *"When onboarding onto complex technical specifications or regulatory standards, I need to navigate relationships across hundreds of pages of documentation, so that I can understand system dependencies without manual cross-referencing."*

---

## 6. Competitive Landscape Analysis

| Solution | Primary Positioning | Key Strengths | Critical Gaps & Weaknesses | CognivueAI Differentiation |
| :--- | :--- | :--- | :--- | :--- |
| **NotebookLM** (Google) | Personal research notebook & document synthesis. | Excellent conversational grounding; Gemini long-context support; audio overview generator. | Consumer/research focused; no enterprise RBAC; no local air-gapped deployment; no structured risk lenses or multi-agent debate. | **Enterprise Sovereignty & Multi-Perspective Analysis:** Local Ollama support for air-gapped security, automated Legal Risk Lens, and 3-agent deliberative council. |
| **Harvey AI** | Elite legal AI platform built on OpenAI. | Deep legal fine-tuning; strong law firm brand recognition; specialized legal workflows. | Prohibitively expensive for mid-market; closed ecosystem; cloud-only (no on-premise execution); strict waitlists. | **Accessible Dual-Tier Architecture:** Transparent pricing, self-hostable local LLM tier, multimodal spreadsheet and image support. |
| **Hebbia** | Matrix search & financial document diligence. | Powerful table comparison grid; multi-document parallel querying across 10-Ks. | High enterprise cost; financial/PE focus; limited legal liability extraction; closed cloud infrastructure. | **Contract Risk Wedge & Agent Council:** Deliberative 3-agent debate that surfaces conflicting viewpoints (Auditor vs. Operator vs. Strategist). |
| **Glean** | Enterprise search across workplace apps (Slack, Jira, Drive). | Deep workplace connectors; enterprise permissions; widespread intranet search. | Broad general search without deep analytical reasoning; weak at parsing complex visual tables/scans; no contract risk scoring. | **Deep Document Intelligence:** Purpose-built for intensive document scrutiny, clause-by-clause extraction, and compliance scoring. |
| **ChatGPT / Claude Web** (File Upload) | Generalist conversational AI assistants. | Best-in-class reasoning; high user familiarity; versatile text manipulation. | Data privacy concerns; unpredictable hallucination rate on dense contracts; lacks persistent workspace collections; zero enterprise audit trail. | **Grounded RAG with Citations:** Strict evidence verification (`SUPPORTED` vs `INSUFFICIENT_EVIDENCE`), structured schemas, and zero data leakage. |

---

## 7. Current Feature Implementation Audit

Every feature in the CognivueAI codebase has been audited and classified into three distinct development states:
- **Implemented:** Fully written, tested in backend/frontend, operational in current codebase.
- **Partial:** Code and endpoint exist, but rely on deterministic fallbacks, in-memory simulations, or lack full database persistence.
- **Planned:** Architecture defined and scheduled on roadmap, but no production code committed yet.

| Module / Feature | Codebase Reference | Implementation State | Technical Notes & Current Reality |
| :--- | :--- | :--- | :--- |
| **JWT Authentication** | `backend/app/api/v1/endpoints/auth.py` | **Implemented** | JWT HS256 bearer tokens, bcrypt password hashing, register/login/me flows. |
| **PDF Extraction (Native & OCR)** | `backend/app/processing/extractors.py` | **Implemented** | PyMuPDF native extraction; renders 150 DPI pixmaps and triggers Vision OCR when native text $< 20$ characters. |
| **Office & Data Extractors** | `backend/app/processing/extractors.py` | **Implemented** | Full parsers for `.docx`, `.xlsx`, `.csv`, `.json`, and images (`PNG`, `JPEG`, `WebP`, `TIFF`, `BMP`). |
| **Structure-Aware Chunking** | `backend/app/processing/chunking.py` | **Implemented** | Heading detection, Markdown table preservation, 1,000 char max, 150 char overlap tail. |
| **Background Processing Pipeline** | `backend/app/processing/pipeline.py` | **Implemented** | Asynchronous execution: `UPLOADING` $\to$ `EXTRACTING_TEXT` $\to$ `EXTRACTING_ENTITIES` $\to$ `GENERATING_EMBEDDINGS` $\to$ `READY`. |
| **Hybrid Retrieval Engine** | `backend/app/retrieval/engine.py` | **Implemented** | In-memory BM25 + cosine vector similarity + phrase boost (+3.0) + section boost (+1.5) + RRF fusion ($k=60$). |
| **pgvector Database Storage** | `backend/app/models/domain.py` | **Implemented** | PostgreSQL `VECTOR(768)` column configured; SQLite dev mode serializes vectors to JSON arrays. |
| **HNSW Vector Pushdown Index** | `backend/app/retrieval/engine.py` | **Partial** | Candidate chunks are currently filtered in Python memory; native database SQL vector index operators are planned for high-scale. |
| **Evidence Grounding & RAG Status** | `backend/app/api/v1/endpoints/query.py` | **Implemented** | Evaluates answer text against evidence; outputs `SUPPORTED`, `PARTIALLY_SUPPORTED`, or `INSUFFICIENT_EVIDENCE`. |
| **Multi-Perspective Lenses** | `backend/app/api/v1/endpoints/ollama.py` | **Implemented** | Dynamic extraction of Legal Risk, Action Items, Financial, and Semantic lenses via structured JSON output. |
| **3-Agent Council Debate** | `backend/app/api/v1/endpoints/ollama.py` | **Implemented** | Auditor, Strategist, and Operator simulation generating health scores, debate logs, and consensus recommendations. |
| **Document Compare Matrix** | `backend/app/api/v1/endpoints/compare.py` | **Implemented** | Structured diff matrix returning similarities, differences, missing info, and clause presences. |
| **Schema-Driven Field Extraction** | `backend/app/api/v1/endpoints/extract.py` | **Implemented** | Dynamic JSON Schema generation and enforcement for structured field extraction. |
| **Collections Management** | `backend/app/api/v1/endpoints/collections.py`| **Implemented** | Full CRUD for organizing documents into workspaces. |
| **Spatial Knowledge Graph Canvas** | `backend/app/knowledge/extractor.py` | **Partial** | Entity, concept, and relationship extraction operational; frontend visual canvas uses static topological layout with dynamic nodes. |
| **Dual AI Provider Integration** | `backend/app/ai/provider.py` | **Implemented** | Supports Google Gemini (1.5/2.0) and local Ollama REST endpoints with streaming generators. |
| **Enterprise SSO (SAML/OIDC)** | N/A | **Planned** | Roadmap v1 Enterprise requirement; not currently implemented. |
| **Organization Multi-Tenancy & RBAC**| N/A | **Planned** | Current authorization filters by individual `user_id`; multi-user organizations and roles (Admin/Editor/Viewer) are planned. |
| **Audit Logging & Telemetry** | N/A | **Planned** | Standard system logging present; immutable compliance query audit log is scheduled for v1. |

---

## 8. Success Metrics & Key Performance Indicators (KPIs)

Metrics are categorized into North-Star, Input, and Guardrail metrics. All figures marked with *(assumption, validate)* represent initial operating targets to be validated against empirical pilot benchmarks.

### 8.1 North-Star Metric
- **Verified Audit Time per Agreement (VATA):** Median time required for a legal reviewer to complete a contract risk audit with 100% verified citation checks.
  - *Baseline:* 210 minutes manual *(assumption, validate)*.
  - *Target:* $\le 30$ minutes with CognivueAI *(assumption, validate)*.

### 8.2 Input Metrics (System Performance & Quality)
| Metric ID | Metric Name | Definition & Measurement | Baseline | Target |
| :--- | :--- | :--- | :--- | :--- |
| **M-IN-01** | **RAG Faithfulness Score** | Percentage of claims in generated answers directly supported by retrieved context (via automated Ragas/TruLens eval). | 72% generic LLM *(assumption, validate)* | $\ge 96.0\%$ *(assumption, validate)* |
| **M-IN-02** | **Citation Precision** | Percentage of provided citations that actually contain the text supporting the associated statement. | 65% generic RAG *(assumption, validate)* | $\ge 95.0\%$ *(assumption, validate)* |
| **M-IN-03** | **Citation Recall** | Percentage of required evidence passages correctly retrieved and cited in the final output. | 70% *(assumption, validate)* | $\ge 90.0\%$ *(assumption, validate)* |
| **M-IN-04** | **Key Clause Extraction F1** | F1 score for identifying standard and non-standard contract clauses (CUAD benchmark). | 68% *(assumption, validate)* | $\ge 92.0\%$ *(assumption, validate)* |
| **M-IN-05** | **Native Ingestion Throughput** | End-to-end processing time for a 30-page native text PDF document. | 45 sec *(assumption, validate)* | $\le 12$ sec *(assumption, validate)* |

### 8.3 Guardrail Metrics (Safety, Trust & Reliability)
| Metric ID | Metric Name | Definition & Measurement | Baseline | Target |
| :--- | :--- | :--- | :--- | :--- |
| **M-GR-01** | **Unverified Hallucination Rate** | Percentage of generated assertions marked `SUPPORTED` that contain unverified or fabricated facts. | 8.5% generic chat *(assumption, validate)* | $\le 0.5\%$ *(assumption, validate)* |
| **M-GR-02** | **Silent OCR Failure Rate** | Percentage of scanned pages where OCR produces empty text without raising a warning to the user. | 5.0% *(assumption, validate)* | **$0.0\%$ (Strict error catch)** |
| **M-GR-03** | **Local Perimeter Data Leakage** | Occurrences of unencrypted network traffic exiting local perimeter when Ollama provider is selected. | N/A | **0 occurrences (Zero egress)** |
| **M-GR-04** | **Query Service Uptime** | Availability of API retrieval and conversation endpoints under standard SLA. | 99.0% *(assumption, validate)* | $\ge 99.9\%$ (Excluding cloud AI outages) |

---

## 9. Phased Product Roadmap

```
┌─────────────────────────────────┐   ┌─────────────────────────────────┐   ┌─────────────────────────────────┐
│         PHASE 1: MVP            │   │      PHASE 2: v1 ENTERPRISE     │   │      PHASE 3: v2 INTELLIGENCE   │
│   "The Legal Risk Wedge"        │   │    "Compliance & Team Scale"    │   │      "Autonomous Diligence"     │
├─────────────────────────────────┤   ├─────────────────────────────────┤   ├─────────────────────────────────┤
│ • Native & Scanned PDF Ingest   │   │ • Organization Multi-Tenancy    │   │ • Automated Redline .docx Export│
│ • Structure-Aware Chunking      │   │ • Enterprise SSO (SAML / OIDC)  │   │ • Long-Context Cross-Portfolio  │
│ • Hybrid BM25 + Vector Search   │   │ • Role-Based Access Control     │   │   Analysis (500+ documents)     │
│ • Legal Risk Lens & Citations   │   │ • Immutable Compliance Audit Log│   │ • Audio/Video Multimodal Ingest │
│ • 3-Agent Council Simulation    │   │ • Cross-Encoder Reranker Model  │   │   (Earnings calls, depositions) │
│ • Document Compare Matrix       │   │ • Native pgvector HNSW Pushdown │   │ • Regulatory Drift Webhook      │
│ • Cloud Gemini & Local Ollama   │   │ • Vector Index Re-Embed Pipeline│   │   Alerting (SEC / EU AI Act)    │
└─────────────────────────────────┘   └─────────────────────────────────┘   └─────────────────────────────────┘
```

### 9.1 Rationale for Scope Cuts from MVP
1. **SSO and Organization Hierarchies:** Cut from MVP to accelerate initial pilot validation with single-seat legal reviewers. Team workspaces and SAML 2.0/OIDC are scheduled for v1.
2. **Automated DOCX Redlining:** Generating redlined contracts with track-changes introduces significant formatting corruption risks. MVP focuses on high-precision risk discovery; automated redline generation is scheduled for v2.
3. **Audio/Video Ingestion:** Meeting recordings and earnings calls introduce distinct transcription failure modes. MVP restricts ingestion strictly to high-value text, tabular, and document image assets.
4. **Dynamic Graph Layout Physics:** The spatial knowledge graph in MVP uses structured pre-calculated layouts rather than heavy client-side physics simulations, prioritizing responsiveness and clarity over decorative animation.

---

## 10. User Stories & Acceptance Criteria

### 10.1 Phase 1 (MVP) Stories: Contract Risk Wedge

#### US-01: Multimodal Contract Ingestion & Parsing
- **As a** Legal Reviewer,
- **I want to** drag and drop a 50-page scanned vendor agreement (PDF or TIFF) into the platform,
- **So that** all clauses, tables, and headers are accurately extracted without manual re-typing.
- **Acceptance Criteria (Given / When / Then):**
  - **Given** an encrypted or password-protected PDF, **When** uploaded, **Then** the system immediately displays a clear error modal: *"Document is password-protected. Please provide an unlocked document."*
  - **Given** a scanned PDF with no native digital text, **When** processed, **Then** the system automatically activates 150 DPI pixmap rendering, runs Vision OCR, and sets `extraction_method: "ocr"` on every page.
  - **Given** an ingestion in progress, **When** viewing the interface, **Then** the `ProcessingStepper` reflects the exact pipeline state (`UPLOADING` $\to$ `EXTRACTING_TEXT` $\to$ `EXTRACTING_ENTITIES` $\to$ `GENERATING_EMBEDDINGS` $\to$ `READY`).

#### US-02: Verified Citation Grounding in RAG Chat
- **As a** Compliance Auditor,
- **I want to** ask *"What is the maximum liability cap and what are the carve-outs?"*,
- **So that** I receive an exact answer accompanied by clickable citations showing the source page and section text.
- **Acceptance Criteria:**
  - **Given** a query on a processed agreement, **When** the AI generates an answer, **Then** each factual claim has a footnote badge `[1]`, `[2]` linking to an exact chunk ID, page number, and section name.
  - **Given** an agreement where no liability cap is specified, **When** queried, **Then** the system MUST respond: *"I couldn't find enough information in the selected documents to answer this confidently."* and mark the response as `INSUFFICIENT_EVIDENCE`.
  - **Given** a user clicks on a citation pill, **When** clicked, **Then** the document viewer scrolls directly to the referenced page and highlights the source passage.

#### US-03: Legal Risk Lens & Liability Extraction
- **As an** In-House Counsel,
- **I want to** select the "Legal Risk Lens" on a Master Services Agreement,
- **So that** uncapped indemnities, governing law, termination notice periods, and IP ownership clauses are automatically extracted into a structured checklist.
- **Acceptance Criteria:**
  - **Given** a processed contract, **When** the Legal Risk Lens is triggered, **Then** the system returns a structured list containing Severity (`high`, `medium`, `low`), Category Badge (`CRITICAL RISK`, `COMPLIANCE`, `PROTECTION`), Description, and Legal Impact.
  - **Given** an agreement with unlimited indemnification for data breaches, **When** analyzed, **Then** an item titled *"Uncapped Liability Exposure"* is generated with Severity `high`.

#### US-04: 3-Agent Council Deliberation
- **As a** Corporate Risk Officer,
- **I want to** run a 3-agent Council Debate on an enterprise proposal or contract,
- **So that** I can observe conflicting critiques between Legal, Business, and Operations before executive sign-off.
- **Acceptance Criteria:**
  - **Given** an agreement, **When** the Council Debate is triggered, **Then** the platform returns a composite Health Score (1–100), an overarching Verdict, individual agent scores (Auditor, Strategist, Operator), and structured debate logs.
  - **Given** an agreement with extreme legal exposure, **When** evaluated, **Then** the Auditor agent casts a `Caution` or `Reject` vote, lowering the composite Health Score below 75, and outputs actionable consensus recommendations.

#### US-05: Air-Gapped Local Model Execution
- **As an** Information Security Officer,
- **I want to** configure CognivueAI to use a local Ollama instance running `llama3.2`,
- **So that** highly confidential M&A agreements are processed entirely within our internal network with zero external data egress.
- **Acceptance Criteria:**
  - **Given** the AI Provider is set to `ollama` in `/settings`, **When** documents are processed, chunked, embedded, and queried, **Then** zero network packets are transmitted to external endpoints (verified via telemetry egress checks).
  - **Given** the local Ollama server is offline or unreachable, **When** a user initiates an action, **Then** the interface displays a clear warning: *"Local AI service unreachable at http://localhost:11434. Please verify that Ollama is running."*

---

## 11. Functional Requirements Matrix (MoSCoW)

| Requirement ID | Module | Description | MoSCoW | Impl. State |
| :--- | :--- | :--- | :--- | :--- |
| **FR-INGEST-01** | Ingestion | Support drag-and-drop upload for PDF, DOCX, XLSX, CSV, JSON, PNG, JPEG, WebP up to 100MB per file. | **Must Have** | Implemented |
| **FR-INGEST-02** | Ingestion | Automatic digital text detection with automatic fallback to 150 DPI page pixmap Vision OCR for scanned pages. | **Must Have** | Implemented |
| **FR-INGEST-03** | Ingestion | Asynchronous state machine tracking 8 states with real-time progress visualization on frontend. | **Must Have** | Implemented |
| **FR-CHUNK-01** | Processing | Structure-aware chunking preserving Markdown headings, numbered clauses, and full tabular boundaries. | **Must Have** | Implemented |
| **FR-RAG-01** | Retrieval | Hybrid retrieval fusing dense cosine vector similarity with sparse BM25 scoring via Reciprocal Rank Fusion ($k=60$). | **Must Have** | Implemented |
| **FR-RAG-02** | Retrieval | Contextual boosting: +3.0 boost for exact query phrase match, +1.5 boost for section header keyword match. | **Must Have** | Implemented |
| **FR-RAG-03** | Retrieval | Mandatory evidence citations linking every assistant assertion to document ID, page number, and chunk snippet. | **Must Have** | Implemented |
| **FR-RAG-04** | Retrieval | Automated RAG status classification: `SUPPORTED`, `PARTIALLY_SUPPORTED`, or `INSUFFICIENT_EVIDENCE`. | **Must Have** | Implemented |
| **FR-LENS-01** | Intelligence | Multi-Perspective Analytical Lenses: Legal Risk, Action Items, Financial Metrics, and Semantic Architecture. | **Must Have** | Implemented |
| **FR-COUNCIL-01** | Intelligence | 3-Agent Council Debate simulation: Legal Auditor, Business Strategist, Technical Operator with Health Score. | **Must Have** | Implemented |
| **FR-COMPARE-01** | Intelligence | Side-by-side multi-document comparative diff matrix identifying conflicting clauses and discrepancies. | **Must Have** | Implemented |
| **FR-EXTRACT-01** | Intelligence | Dynamic JSON Schema extraction enabling custom structured field extraction from unstructured documents. | **Must Have** | Implemented |
| **FR-SOV-01** | Sovereignty | Support for Google Gemini (Cloud) and Ollama (Local) with runtime switching in `/settings`. | **Must Have** | Implemented |
| **FR-SEC-01** | Security | Document-level user isolation preventing cross-tenant data leakage in vector search and conversations. | **Must Have** | Implemented |
| **FR-VEC-01** | Database | Native PostgreSQL + pgvector HNSW index execution for enterprise-scale ($> 100\text{k}$ chunks) retrieval. | **Should Have** | Partial |
| **FR-MIG-01** | Sovereignty | Automated vector re-embedding migration pipeline when switching between Gemini and Ollama embedding spaces. | **Should Have** | Planned |
| **FR-RERANK-01** | Retrieval | Cross-encoder reranker stage (e.g. BGE-Reranker-Large) applied to top 25 candidates before prompt injection. | **Should Have** | Planned |
| **FR-RBAC-01** | Security | Multi-user Organization support with Role-Based Access Control (Admin, Legal Reviewer, Auditor, Viewer). | **Should Have** | Planned |
| **FR-SSO-01** | Security | Enterprise Single Sign-On via SAML 2.0 and OIDC (Okta, Azure AD / Entra ID, Google Workspace). | **Should Have** | Planned |
| **FR-AUDIT-01** | Compliance | Immutable audit logging recording user, document, timestamp, query text, and retrieved citation IDs. | **Should Have** | Planned |
| **FR-REDLINE-01** | Intelligence | Automated export of contract redlines back to Word `.docx` with tracked changes. | **Could Have** | Planned |
| **FR-STREAM-01** | UX | Full WebSocket / Server-Sent Events (SSE) streaming for Council Debate logs and conversation responses. | **Could Have** | Partial |
| **FR-AV-01** | Ingestion | Multimodal audio/video ingestion for meeting recordings and earnings calls. | **Won't Have (v1)**| Planned (v2)|

---

## 12. Non-Functional Requirements (NFRs)

All performance benchmarks are tiered based on execution mode (Cloud AI vs. Local Hardware) and document type (Native Text vs. Scanned Vision OCR).

### 12.1 Latency & Performance Targets

| Processing Tier | Operation / Workload | Baseline Assumption | Maximum Latency SLA | Target Latency |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1: Cloud Gemini** | Ingest 30-page Native PDF | Internet connection $\ge 50\text{ Mbps}$ | $\le 15.0\text{ sec}$ *(assumption, validate)* | $\le 8.0\text{ sec}$ *(assumption, validate)* |
| **Tier 1: Cloud Gemini** | Ingest 30-page Scanned PDF (OCR) | 150 DPI pixmaps, Gemini Vision | $\le 45.0\text{ sec}$ *(assumption, validate)* | $\le 25.0\text{ sec}$ *(assumption, validate)* |
| **Tier 1: Cloud Gemini** | Hybrid RAG Query Response | Top-5 chunks retrieved + generated | $\le 2.5\text{ sec}$ *(assumption, validate)* | $\le 1.2\text{ sec}$ *(assumption, validate)* |
| **Tier 1: Cloud Gemini** | Council Debate Simulation | 3 agents + health score synthesis | $\le 5.0\text{ sec}$ *(assumption, validate)* | $\le 3.0\text{ sec}$ *(assumption, validate)* |
| **Tier 2: Local Ollama** | Ingest 30-page Native PDF | Apple M3 Max / RTX 4080 (32GB) | $\le 30.0\text{ sec}$ *(assumption, validate)* | $\le 18.0\text{ sec}$ *(assumption, validate)* |
| **Tier 2: Local Ollama** | Ingest 30-page Scanned PDF (OCR) | Local vision model (e.g. LLaVA/Qwen-VL)| $\le 120.0\text{ sec}$ *(assumption, validate)*| $\le 60.0\text{ sec}$ *(assumption, validate)* |
| **Tier 2: Local Ollama** | Hybrid RAG Query Response | 7B quantized model (4-bit), Top-5 | $\le 6.0\text{ sec}$ *(assumption, validate)* | $\le 3.5\text{ sec}$ *(assumption, validate)* |
| **Tier 2: Local Ollama** | Council Debate Simulation | 3 structured JSON calls sequential | $\le 15.0\text{ sec}$ *(assumption, validate)* | $\le 8.0\text{ sec}$ *(assumption, validate)* |

### 12.2 Hardware & Environment Constraints
- **Local Ollama Minimum Server Hardware:** 8-core x86_64 CPU or Apple Silicon (M2/M3), 32 GB RAM, Dedicated GPU with $\ge 12\text{ GB}$ VRAM (NVIDIA RTX 3080/4080 or unified Apple memory).
- **Document Sizing Limits:** Maximum single document size: 100 MB. Maximum page count per document in MVP: 250 pages.
- **Concurrent Request Capacity:** Backend ASGI server must support 50 concurrent active RAG streaming sessions per standard compute instance (4 vCPU, 8 GB RAM).

---

## 13. AI Quality & Evaluation Framework

To eliminate unverified claims of "zero hallucinations," CognivueAI establishes a continuous empirical evaluation pipeline.

### 13.1 Golden Datasets & Benchmark Suites
1. **Legal Contract Benchmark (CUAD Adaptation):** 50 Master Services Agreements and NDAs annotated by legal professionals across 41 standard clause types (Indemnification, Limitation of Liability, Governing Law, IP Ownership, Term/Termination).
2. **Financial Exhibit Benchmark:** 25 10-K and 10-Q annual filings containing complex multi-column nested financial tables.
3. **Synthetic Adversarial Dataset:** 50 modified agreements containing deliberate contractual contradictions, missing exhibits, and subtle liability carve-outs.

### 13.2 Core Evaluation Metrics

$$\text{RAG Triad Assessment}$$

```
                ┌─────────────────────────────────┐
                │          USER QUESTION          │
                └──────────────┬──────────────────┘
                               │
            Context Relevance  │  Answer Relevance
            (Target: >= 90%)   │  (Target: >= 95%)
                               │
                ┌──────────────▼──────────────────┐
                │        RETRIEVED CONTEXT        │
                └──────────────┬──────────────────┘
                               │
                         Faithfulness
                       (Target: >= 96%)
                               │
                ┌──────────────▼──────────────────┐
                │        GENERATED ANSWER         │
                └─────────────────────────────────┘
```

1. **Faithfulness Score (Target: $\ge 96.0\%$):** Evaluates whether every factual assertion in the response is mathematically entailed by the retrieved context.
2. **Citation Verification Rate (Target: $\ge 95.0\%$):** Automated verification that the specific page and section cited actually contains the claim made by the assistant.
3. **Key Clause Extraction F1 (Target: $\ge 92.0\%$):** Precision and recall of extracted contract parameters (caps, notice days, jurisdiction).

### 13.3 CI/CD Regression Testing & Human Sampling
- **Automated Pull Request Eval Gate:** Every code change affecting prompts, chunking algorithms, or AI provider settings triggers an automated evaluation run against a 20-document subset. If Faithfulness drops by $> 1.0\%$ or Citation Precision drops by $> 1.5\%$, the build fails.
- **Weekly Human Review Sampling:** An automated cron job selects a random 5% sample of production queries (with user consent under enterprise agreement). A domain expert scores the response for legal accuracy, citation correctness, and completeness.

---

## 14. Responsible AI, Trust & Governance

### 14.1 "Not Legal Advice" Framing & Guardrails
- **Mandatory Interface Disclaimer:** Displayed prominently in the footer and document inspector:  
  > *"CognivueAI is an AI-powered document intelligence and auditing platform. It does not provide legal representation or binding legal opinions. All outputs, risk scores, and extracted clauses must be reviewed and verified by qualified counsel."*
- **Terms of Service Enforcement:** Prohibits automated execution of contract approvals or legal filings without human attorney sign-off.

### 14.2 Human-in-the-Loop (HITL) Verification
- The interface enforces verification by design: Clicking any citation immediately splits the screen, navigates to the exact page, and highlights the source passage in high-contrast cyan.
- Users can flag incorrect extractions with a single click, sending the tuple (Question, Retrieved Chunks, Generated Answer, User Correction) to the internal evaluation dataset.

### 14.3 Council "Health Score" Calibration & Caveats
- **Definition:** The Composite Health Score (1–100) is a weighted calculation reflecting three domain evaluations:
  $$\text{Health Score} = 0.45 \times S_{\text{Auditor}} + 0.30 \times S_{\text{Strategist}} + 0.25 \times S_{\text{Operator}}$$
- **Calibration:**
  - $S < 60$ (**High Risk / Rejected**): Uncapped liability detected, governing law missing, or critical operational blockers identified.
  - $60 \le S < 80$ (**Approved with Caution**): Standard commercial terms present, but non-standard indemnities or aggressive milestones require mitigation.
  - $S \ge 80$ (**Favorable / Approved**): Standard mutual protections, clear financial terms, and verified feasibility.
- **Explicit Caveats:** The Health Score is an illustrative composite metric derived from model analysis. It must not be used as an autonomous gating mechanism for contract execution.

---

## 15. Security, Privacy & Enterprise Compliance

```
┌────────────────────────────────────────────────────────────────────────┐
│                      DATA PERIMETER CONTROL BOUNDARY                   │
│                                                                        │
│   ┌────────────────────────────────────────────────────────────────┐   │
│   │                 LOCAL PERIMETER (AIR-GAPPED)                   │   │
│   │                                                                │   │
│   │   FastAPI Service  ◄──►  PostgreSQL + pgvector                 │   │
│   │         ▲                                                      │   │
│   │         │ (Internal HTTP)                                      │   │
│   │         ▼                                                      │   │
│   │   Ollama Service (Llama 3.2 / Mistral / Qwen 2.5)              │   │
│   │   [No external network egress - strict enterprise sandbox]    │   │
│   └────────────────────────────────────────────────────────────────┘   │
│                                                                        │
│ - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -  │
│                                                                        │
│   ┌────────────────────────────────────────────────────────────────┐   │
│   │                 OPTIONAL CLOUD EGRESS (EXPLICIT)               │   │
│   │                                                                │   │
│   │   FastAPI Service  ──(TLS 1.3 encrypted egress)──►             │   │
│   │                                       Google Gemini Cloud API  │   │
│   │   [Requires explicit user consent & API key configuration]     │   │
│   └────────────────────────────────────────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
```

### 15.1 Enterprise Data Sovereignty & Perimeter Disclosure
- **Explicit Egress Warning:** When an administrator or user switches the active AI Provider to Google Gemini in `/settings`, the UI presents a mandatory modal:  
  > *"Notice: Selecting Google Gemini will transmit document chunks and queries via encrypted TLS 1.3 to Google Cloud APIs for processing. If your documents are subject to strict data-residency or air-gap restrictions, please use the Local Ollama provider."*
- **Air-Gapped Local Mode:** When configured with Ollama, the entire processing, embedding, retrieval, and synthesis pipeline executes within the host perimeter with zero external network connectivity.

### 15.2 Authentication & Authorization (Phase 2 Roadmap)
- **SSO:** SAML 2.0 and OpenID Connect (OIDC) integration supporting Okta, Microsoft Azure AD (Entra ID), and Google Workspace.
- **Role-Based Access Control (RBAC):**
  - **Organization Admin:** Manage users, security policies, AI provider configurations, and billing.
  - **Legal Lead / Reviewer:** Full access to upload, edit, query, compare, and delete documents in assigned collections.
  - **Auditor (Read-Only):** Can view processed documents, run queries, and export reports; cannot upload or delete documents.

### 15.3 Encryption, Retention & Compliance Frameworks
- **Encryption in Transit:** Mandatory TLS 1.3 for all web traffic, API requests, and database connections.
- **Encryption at Rest:** Storage volumes encrypted via AES-256; PostgreSQL tables and vector columns encrypted via transparent data encryption.
- **Data Retention & Right to Be Forgotten:** Documents, chunks, pages, facts, and conversation histories are permanently deleted across all tables upon user request (cascade deletion enforced).
- **Compliance Alignment:**
  - **GDPR (EU):** Data minimization, purpose limitation, and full erasure compliance.
  - **India Digital Personal Data Protection (DPDP) Act 2023:** Lawful processing notices, verifiable consent logging, and local data hosting compatibility.
  - **SOC 2 Type II Readiness:** Immutable audit trails, centralized error monitoring, and continuous access control enforcement.

---

## 16. UX Failure States & Edge-Case Behaviors

The system must never fail silently. Every abnormal state provides an informative, actionable interface state.

| State / Edge Case | Trigger Condition | What the User Sees in the UI | Actionable Recovery Option |
| :--- | :--- | :--- | :--- |
| **Empty State** | User opens repository or collection with 0 documents. | Elegant cosmic illustration with text: *"No documents in this workspace yet."* | Prominent *"Upload Document"* primary CTA button. |
| **Loading State** | Document ingestion or complex RAG query underway. | Animated `ProcessingStepper` highlighting current stage with elapsed timer. | Option to minimize to background and receive notification. |
| **Encrypted / Corrupt File** | User uploads password-protected or malformed PDF. | High-visibility amber card: *"Document is password-protected or corrupt."* | Button: *"Remove & Upload Unlocked File"*. |
| **Bad OCR / Illegible Scan** | Document contains blurred, low-resolution scanned imagery. | Warning banner: *"Low OCR confidence on pages 4, 7, 12. Text may be incomplete."* | Button: *"Inspect OCR Text"* with option to re-upload high-res copy. |
| **Low-Confidence / No Evidence** | Query cannot be answered from document content. | Assistant message: *"I couldn't find enough information in the selected documents to answer this confidently."* Badge: `INSUFFICIENT_EVIDENCE`. | Suggestion chips: *"Try rephrasing query"* or *"Select additional documents"*. |
| **Conflicting Multi-Doc Clauses** | Compare mode detects contradictory clauses across versions. | Split-screen difference card with red/amber badges: *"Clause Conflict: Liability Cap varies from $1M (Doc A) to $500k (Doc B)"*. | Button: *"Export Conflict Matrix"*. |
| **Rate Limit / Quota Exceeded** | Cloud Gemini API quota exhausted (HTTP 429). | Notification modal: *"Gemini API rate limit reached. Retrying in 12s..."* with countdown. | Button: *"Switch to Local Ollama Provider"* in settings. |
| **Local LLM Server Offline** | Backend cannot establish connection to `localhost:11434`. | Alert banner: *"Local AI server unreachable at http://localhost:11434."* | Step-by-step guidance: *"Ensure Ollama is started (`ollama serve`) and model is pulled."* |

---

## 17. Risks, Assumptions, Dependencies & Open Questions

### 17.1 Strategic & Technical Risks
1. **Vector Space Incompatibility:** Switching between Gemini embeddings and Ollama embeddings causes cross-retrieval failure. *Mitigation:* Explicit provider tagging on document records and an asynchronous re-embedding migration queue.
2. **Vision OCR Latency on Long Agreements:** Running vision OCR on 100+ scanned pages creates processing bottlenecks. *Mitigation:* Selective OCR (only runs on pages where native text is $< 20$ chars) and parallel page batching.
3. **Local Hardware Variation:** Local Ollama performance varies wildly across customer laptops. *Mitigation:* Clear system prerequisites check on application boot and automated hardware tier detection.

### 17.2 The 10 Most Important Open Questions Before Building

Before engineering Phase 2 enhancements, leadership and product stakeholders must resolve the following 10 questions:

1. **Embedding Migration Policy:** When an enterprise toggles between Cloud Gemini and Local Ollama, should the platform automatically re-embed all historical documents in the background, or maintain separate isolated vector collections per provider?
2. **Pilot Cohort Definition:** Who are the specific 5 pilot design partners for the Legal Risk wedge (e.g., enterprise legal departments vs. boutique commercial law firms), and what is their dominant contract format?
3. **Chunking Tuning Validation:** Does the current default (1,000 max characters, 150 overlap) preserve sufficient context for multi-paragraph contract indemnity clauses, or should chunking be tied directly to numbered legal sections?
4. **Local OCR Strategy:** For fully air-gapped deployments, what local open-source vision OCR model (e.g. Tesseract, PaddleOCR, Qwen2-VL) will serve as the default when Google Gemini Vision is disabled?
5. **Reranker Integration:** Should we incorporate a lightweight cross-encoder reranker (e.g. `bge-reranker-base`) into the local Python pipeline, and what is its latency impact on CPU-only instances?
6. **Health Score Calibration:** What empirical weighting should be assigned to the Legal Auditor vs. Business Strategist vs. Operator to ensure the Council Health Score correlates with real-world contract risk?
7. **Monetization & Pricing Tiering:** Will enterprise pricing be structured per seat, per page ingested, or as an annual software license for on-premise deployments?
8. **Multi-Tenancy Architecture:** In production PostgreSQL deployments, should organization multi-tenancy be enforced via row-level security (RLS) policies or separate database schemas per organization?
9. **Export Formatting:** In Phase 2 contract redlining, what third-party library will handle round-trip `.docx` XML track-changes without breaking complex enterprise formatting?
10. **Regulatory Compliance Certification:** What is the target timeline for completing formal SOC 2 Type II audit certification to satisfy enterprise procurement requirements?

---

## 18. Appendix & Architecture Reference

For detailed database schemas, SQL DDL statements, pgvector HNSW index configurations, MIME dispatch mechanics, and API endpoint request/response models, refer to the complete **Technical Design Document**:
- [Technical Design Document (`docs/TECH_DESIGN.md`)](file:///c:/Users/user/cognivueAI/docs/TECH_DESIGN.md)
