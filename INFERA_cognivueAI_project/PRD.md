# Product Requirements Document (PRD)

## Project: CognivueAI (Infera) — Universal Multimodal Intelligence Platform
**Document Version:** 1.0.0  
**Status:** Approved / Active Baseline  
**Target Release:** v1.0 Enterprise  
**Repository:** `cognivueAI`  

---

## 1. Executive Summary

### 1.1 Product Vision
**CognivueAI** (codename: **Infera**) is an enterprise-grade Universal Multimodal Intelligence Platform designed to ingest, process, synthesize, and reason over unstructured documents, scanned media, spreadsheets, and visual assets. Rather than acting as a standard text-summarization tool, CognivueAI converts static unstructured data into an **interactive, evidence-grounded knowledge graph** with hybrid semantic-lexical retrieval, multi-perspective analytical lenses, and a 3-agent deliberative council.

### 1.2 Core Value Proposition
- **Multimodal Universal Ingestion:** Seamlessly handles native and scanned PDFs, Word (.docx), Excel spreadsheets (.xlsx, .csv), JSON, and high-resolution images (PNG, JPEG, WebP, TIFF, BMP) with automatic OCR and spatial visual understanding.
- **Evidence-Grounded RAG:** Hybrid BM25 lexical keyword ranking combined with 768-dimensional dense vector embeddings (`pgvector`), section header boosting, and exact-phrase matching to eliminate hallucinations.
- **Spatial Knowledge Graph:** Automatically extracts domain entities, concepts, factual triples (Subject-Predicate-Object), and relational dependencies into an interactive topological graph.
- **Autonomous Multi-Agent Council:** Features an automated 3-agent deliberative debate (Legal Auditor, Business Strategist, Technical Operator) to evaluate document viability, surface hidden liabilities, and deliver consensus execution plans.
- **Hybrid AI Sovereignty:** Zero vendor lock-in with dual-tier support for Cloud AI (Google Gemini 1.5/2.0) and Local Offline LLMs (Ollama with Llama 3.2, Mistral, Qwen 2.5).

---

## 2. Target Personas & Primary Use Cases

| Persona | Primary Needs & Pain Points | CognivueAI Solution |
| :--- | :--- | :--- |
| **Legal & Compliance Counsel** | Reviewing dense 80+ page master service agreements, finding uncapped liabilities, missing indemnity clauses. | **Legal Risk Lens & Auditor Agent**: Flags compliance gaps, uncapped indemnities, and termination notice windows with citation breadcrumbs. |
| **Financial & Investment Analysts** | Extracting balance sheet tables, comparing multi-quarter 10-K filings, verifying audit notes across versions. | **Excel/Table Extractor & Document Compare**: Multi-document delta matrix, variance isolation, and tabular schema extraction. |
| **Enterprise Executives & Product Leads** | Synthesizing proposals, evaluating operational risk vs. ROI before sign-off. | **3-Agent Council Debate**: Instant 360-degree review with Auditor, Strategist, and Operator votes, health scores, and consensus steps. |
| **Knowledge Workers & Engineers** | Searching across siloed documentation, extracting structured database fields from unstructured text. | **Hybrid RAG & Structured Schema Extraction**: Natural language query with verified citations, plus JSON Schema-guided field extraction. |

---

## 3. Product Architecture & System Topology

### 3.1 High-Level Architecture Diagram
```
┌────────────────────────────────────────────────────────────────────────┐
│                        NEXT.JS 16 CLIENT (UI/UX)                       │
│  - Cosmic Dark Theme & Glassmorphism   - Processing Stepper Visualizer │
│  - 3-Column Document Intelligence      - Spatial Knowledge Graph UI    │
│  - Multi-Perspective Lens Switcher     - 3-Agent Council Debate UI     │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ REST / JSON (JWT Auth)
┌───────────────────────────────────▼────────────────────────────────────┐
│                        FASTAPI BACKEND SERVICE                         │
│  ┌───────────────────────┐ ┌───────────────────┐ ┌──────────────────┐  │
│  │  Documents / Ingest   │ │  Hybrid Retrieval │ │  Knowledge Engine│  │
│  │  (PDF, DOCX, XLSX, IMG)│ │  (BM25 + pgvector)│ │  (Entities/Triples│  │
│  └───────────────────────┘ └───────────────────┘ └──────────────────┘  │
│  ┌───────────────────────┐ ┌───────────────────┐ ┌──────────────────┐  │
│  │  Multi-Agent Council  │ │  Compare Engine   │ │  Schema Extractor│  │
│  │  (Auditor/Strat/Oper) │ │  (Cross-Doc Delta)│ │  (JSON Schema)   │  │
│  └───────────────────────┘ └───────────────────┘ └──────────────────┘  │
└──────────────────┬───────────────────────────────┬─────────────────────┘
                   │                               │
┌──────────────────▼───────────────┐ ┌─────────────▼─────────────────────┐
│          STORAGE LAYER           │ │             AI PROVIDERS          │
│ - PostgreSQL + pgvector (768-dim)│ │ - Google Gemini 1.5 / 2.0 (Cloud) │
│ - SQLite (Local Dev Mode)        │ │ - Ollama (Llama 3.2, Mistral,     │
│ - Local File Storage System      │ │   Qwen 2.5 - Local Sovereign)     │
└──────────────────────────────────┘ └───────────────────────────────────┘
```

---

## 4. Detailed Feature Specifications

### 4.1 Multimodal Ingestion & Processing Pipeline
- **Supported Formats:**
  - **PDF (`application/pdf`):** PyMuPDF (`fitz`) native text extraction with digital text detection. If native text is absent (scanned document), high-resolution pixmaps (150 DPI) are rendered for Vision AI OCR.
  - **Word (`.docx`):** Heading hierarchy, paragraph structure, and formatted table preservation.
  - **Spreadsheets (`.xlsx`, `.csv`):** Multi-sheet traversal with sheet name headers, row-level serialization, and matrix structures.
  - **Structured Data (`.json`):** Key-value inspection, array summarization, and formatted code-block chunking.
  - **Images (`image/png`, `image/jpeg`, `image/webp`, `image/tiff`, `image/bmp`):** Binary header validation, dimension extraction (e.g. VP8/VP8L/VP8X decoding for WebP), followed by vision-based multimodal textual and diagrammatic extraction.
- **Asynchronous Pipeline States:**
  1. `UPLOADING`: Initial payload stream received.
  2. `UPLOADED`: Persisted to local disk storage with unique UUID.
  3. `PROCESSING`: Extractor selected via MIME type detection.
  4. `EXTRACTING_TEXT`: Extraction of textual and visual components per page.
  5. `EXTRACTING_ENTITIES`: Autonomous extraction of named entities, concepts, and relationships.
  6. `GENERATING_EMBEDDINGS`: Generation of 768-dimensional dense vector embeddings.
  7. `READY`: Document fully indexed and ready for retrieval and intelligence workflows.
  8. `FAILED`: Terminal error state with descriptive `error_message` stored for user inspection.

### 4.2 Hybrid Retrieval Engine (RAG)
- **Dense Vector Search:** 768-dimensional embeddings generated for each document chunk. Stored in `pgvector` for cosine similarity ranking.
- **Sparse BM25 Lexical Search:** Tokenized keyword search accounting for document term frequencies, inverse document frequency (IDF), and document length normalization ($k_1 = 1.5, b = 0.75$).
- **Context Boost Mechanics:**
  - Exact phrase matching boost: $+3.0$
  - Section header match boost: $+1.5$
- **Reranking & Fusion:** Combines normalized BM25 scores and vector cosine similarities with configurable weights (default: 50% dense, 50% lexical).
- **Evidence Verification:** Every RAG output references source chunk IDs, page numbers, text snippets, and relevance scores.

### 4.3 Knowledge Graph & Entity Explorer
- **Entity Extraction:** Identifies entities (Person, Organization, System, Regulation, Technology, Metric) with descriptions.
- **Fact Triples:** Generates factual assertions in `Subject -> Predicate -> Object` format tied directly to source chunks with confidence ratings.
- **Relationship Mapping:** Connects entities across the document via directional labeled edges (`depends_on`, `regulates`, `mitigates_risk`, `powers_architecture`).
- **Interactive Visualization:** Node-edge graph rendering with color-coded node categories, node risk/importance scores (1–100), and interactive edge inspectors.

### 4.4 Cognitive Intelligence Features

#### 4.4.1 Multi-Perspective Analytical Lenses (`/api/v1/ollama/lens`)
Enables dynamic re-examination of any document through four distinct analytical filters:
1. **Legal Risk Lens:** Uncapped liabilities, indemnification terms, jurisdiction, cancellation periods, and intellectual property terms.
2. **Action Items Lens:** Tactical milestone roadmaps, immediate Week 1 fast wins, operational dependencies, and deadlines.
3. **Financial Lens:** Budget breakdowns, recurring fee structures, penalty clauses, and projected ROI multipliers.
4. **Semantic Lens:** Core ontological concepts, primary user segments, and overarching system architecture.

#### 4.4.2 3-Agent Council Debate (`/api/v1/ollama/debate`)
Simulates an automated multi-agent deliberation panel evaluating document health:
- **👩‍⚖️ Legal & Compliance Auditor:** Focuses on liability exposure, regulatory compliance, indemnification caps, and contractual loopholes.
- **📈 Business Growth Strategist:** Evaluates market positioning, audience demographic targeting, pricing elasticity, and revenue expansion.
- **🔧 Technical Execution Lead (Operator):** Inspects implementation feasibility, architectural dependencies, telemetry, and bottleneck risks.
- **Debate Output:** Comprehensive Health Score (1–100), Verdict (e.g., *Approved with Caution*), individual agent scores/votes, full debate transcript, and consensus recommendations.

#### 4.4.3 Multi-Document Comparative Intelligence (`/api/v1/compare`)
- Ingests multiple document IDs to generate side-by-side comparative matrices.
- Highlights semantic variations, conflicting clauses, timeline discrepancies, and shared entity overlaps.

#### 4.4.4 Structured Schema Extraction (`/api/v1/extract`)
- Accepts arbitrary user-defined JSON schemas with custom field definitions (type, name, description).
- Utilizes structured JSON output enforcement to guarantee deterministic extraction from unstructured texts.

---

## 5. User Interface & Experience Specifications

### 5.1 Design Philosophy: "Cosmic Dark Enterprise"
- **Color Palette:** Deep Void (`#070b12`), Nebula Indigo (`rgba(49, 46, 129, 0.2)`), Cyan Pulse (`#06b6d4`), Emerald accents (`#10b981`), and Amber warnings (`#f59e0b`).
- **Aesthetic Elements:** Glassmorphism (`backdrop-blur-md`, subtle border glows `border-cyan-500/20`), levitating cards with dynamic hover elevations, and responsive micro-interactions.
- **Typography:** Modern, clean sans-serif typography with monospace accents for code snippets and confidence metrics.

### 5.2 Key Views & Navigation Hierarchy
1. **Landing & Authentication (`/`, `/login`, `/signup`):** High-impact cosmic hero presentation with JWT-backed user authentication.
2. **Executive Intelligence Dashboard (`/dashboard`):** System health status, indexed document counters, knowledge entity metrics, quick action launcher.
3. **Document Repository (`/documents`):** Filterable grid/list view with status indicators, metadata badges, file type identifiers, and collection filters.
4. **Multimodal Upload Hub (`/documents/upload`):** Drag-and-drop zone with real-time `ProcessingStepper` visualizer displaying live pipeline progress.
5. **Document Workspace (`/documents/[id]`):** 3-Column enterprise workspace:
   - **Left Column:** Page thumbnail navigator and full text/media page viewer.
   - **Center Column:** Multi-tab analytical inspector (Extracted Chunks, Entities & Facts, Analytical Lenses, Council Debate, Spatial Graph).
   - **Right Column:** Contextual RAG Chat Interface with citation inspector and conversation history.
6. **Multi-Document Comparison Suite (`/compare`):** Multi-select document picker with side-by-side delta matrices and conflict detection.
7. **Curated Collections (`/collections`):** Topic-based workspace organization and cross-document batch querying.
8. **Spatial Knowledge Graph Explorer (`/knowledge`):** Full-screen interactive graph canvas mapping nodes and relationships.
9. **Settings & AI Sovereignty Hub (`/settings`):** AI provider configuration toggling between Cloud (Google Gemini 1.5/2.0) and Local (Ollama Llama 3.2, Mistral, Qwen 2.5), API key storage, and endpoint diagnostics.

---

## 6. Technical Stack & Data Models

### 6.1 Technology Stack
- **Frontend:** Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4, Lucide React icons.
- **Backend:** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy ORM, Alembic.
- **Vector & Database Layer:** PostgreSQL with `pgvector` extension; SQLite fallback with automated schema migration for local development.
- **Document Extractors:** PyMuPDF (`fitz`), `python-docx`, `openpyxl`, standard `csv`, `json`, and custom WebP/binary decoders.
- **AI/LLM Providers:** Google Gemini SDK (`google-generativeai`), Ollama REST Client (`httpx`).
- **Authentication:** OAuth2 with Password Bearer, JWT (HS256), bcrypt password encryption.

### 6.2 Relational & Vector Schema
```sql
-- Users
CREATE TABLE users (
    id VARCHAR PRIMARY KEY,
    email VARCHAR UNIQUE NOT NULL,
    hashed_password VARCHAR,
    name VARCHAR,
    avatar VARCHAR,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Documents
CREATE TABLE documents (
    id VARCHAR PRIMARY KEY,
    user_id VARCHAR REFERENCES users(id),
    name VARCHAR NOT NULL,
    file_name VARCHAR NOT NULL,
    mime_type VARCHAR NOT NULL,
    file_size INTEGER NOT NULL,
    storage_path VARCHAR NOT NULL,
    status VARCHAR DEFAULT 'UPLOADING',
    error_message TEXT,
    page_count INTEGER DEFAULT 0,
    language VARCHAR,
    collection_id VARCHAR REFERENCES collections(id),
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

-- Document Pages
CREATE TABLE document_pages (
    id VARCHAR PRIMARY KEY,
    document_id VARCHAR REFERENCES documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    text TEXT,
    image_url VARCHAR,
    width INTEGER,
    height INTEGER,
    metadata JSON
);

-- Document Chunks & Vector Embeddings
CREATE TABLE document_chunks (
    id VARCHAR PRIMARY KEY,
    document_id VARCHAR REFERENCES documents(id) ON DELETE CASCADE,
    page_id VARCHAR REFERENCES document_pages(id),
    content TEXT NOT NULL,
    chunk_type VARCHAR DEFAULT 'TEXT',
    embedding VECTOR(768),
    metadata JSON
);

-- Knowledge Entities & Relational Triples
CREATE TABLE entities (
    id VARCHAR PRIMARY KEY,
    document_id VARCHAR REFERENCES documents(id),
    name VARCHAR INDEX,
    type VARCHAR INDEX,
    description TEXT,
    metadata JSON
);

CREATE TABLE facts (
    id VARCHAR PRIMARY KEY,
    document_id VARCHAR REFERENCES documents(id),
    subject VARCHAR INDEX,
    predicate VARCHAR INDEX,
    object VARCHAR INDEX,
    source_chunk_id VARCHAR REFERENCES document_chunks(id),
    confidence FLOAT
);

CREATE TABLE relationships (
    id VARCHAR PRIMARY KEY,
    document_id VARCHAR REFERENCES documents(id),
    source_entity_id VARCHAR REFERENCES entities(id),
    target_entity_id VARCHAR REFERENCES entities(id),
    relationship_type VARCHAR INDEX,
    source_evidence_id VARCHAR
);
```

---

## 7. Non-Functional Requirements (NFRs)

### 7.1 Performance & Latency Targets
- **Document Ingestion:** Standard 20-page native PDF fully parsed, chunked, and embedded in $< 5.0$ seconds.
- **RAG Query Latency:** Hybrid search and response generation in $< 1.5$ seconds for standard queries.
- **Lens Analysis & Agent Debate:** Multi-agent council deliberation completed in $< 3.0$ seconds with streaming updates.

### 7.2 Scalability & Reliability
- Asynchronous task execution for non-blocking file ingestion.
- Resilient fallback architectures: Graceful degradation to local deterministic heuristics if cloud or local LLM endpoints experience network interruptions.
- Idempotent database migrations and SQLite-to-PostgreSQL cross-compatibility.

### 7.3 Security & Privacy
- Zero training on user data by default.
- Complete data isolation: Document chunks, conversations, and collections are strictly scoped by `user_id`.
- Local execution capability via Ollama guarantees that sensitive enterprise documents never leave on-premise infrastructure.
- Secure credential management: API keys stored in environment variables or client-controlled session configuration.

---

## 8. Success Metrics & Key Performance Indicators (KPIs)

1. **Retrieval Precision (Mean Reciprocal Rank - MRR):** $> 0.92$ on document ground truth answers.
2. **Zero-Hallucination Rate:** $100\%$ of generated assertions must link back to a valid chunk citation.
3. **Ingestion Reliability:** $> 99.5\%$ success rate across diverse file types (damaged scans, complex tables, multi-column PDFs).
4. **Time-to-Insight Reduction:** Reduce executive contract and report audit time from 45 minutes to $< 90$ seconds.

---

## 9. Future Roadmap & Milestones

### Phase 1: Core Foundation (Current Baseline)
- [x] Multimodal extractors (PDF, DOCX, XLSX, CSV, JSON, Images).
- [x] Hybrid BM25 + pgvector retrieval engine.
- [x] 3-Agent Council Debate & 4-Perspective Analytical Lenses.
- [x] Spatial Knowledge Graph extraction.
- [x] Deterministic Structured Schema Extraction Studio (`/extract`).
- [x] Cosmic Dark Enterprise Next.js UI with live Processing Stepper.

### Phase 2: Enterprise Enhancements (Upcoming)
- [ ] Real-time WebSocket streaming for agent debate logs and RAG answers.
- [ ] Audio/Video multimodal ingestion (meeting recordings, earnings calls).
- [ ] Role-Based Access Control (RBAC) with organization/team hierarchies.
- [ ] Connectors for Google Drive, Microsoft SharePoint, Notion, and Slack.

### Phase 3: Autonomous Action Engines
- [ ] Automated contract redlining and export back to styled `.docx`.
- [ ] Background monitoring agent alerting teams on regulatory/compliance drift.
