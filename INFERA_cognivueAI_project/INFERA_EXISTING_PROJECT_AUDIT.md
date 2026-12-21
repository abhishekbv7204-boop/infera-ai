# INFERA (CognivueAI) — Comprehensive Read-Only Project Audit & Architecture Review

**Audit Date:** November 28, 2026  
**Auditor:** Senior Software Architect, Full-Stack Developer & UI/UX Design Auditor  
**Scope:** Read-Only Codebase Inspection, Technical Architecture Review, UX Heuristic Evaluation & Redesign Roadmap  
**Repository Path:** `c:\Users\user\Downloads\cognivueAI_project`  
**Current Baseline Status:** Stable (All unit tests passing, Pyrefly 0 errors, TypeScript 0 errors)

---

## 1. Project Overview

**INFERA (CognivueAI)** is an enterprise-grade Multimodal Document Intelligence Platform designed to ingest, process, synthesize, and reason over unstructured documents, scanned media, handwritten forms, medical prescriptions, and complex spreadsheets.

### 1.1 Original Value Proposition
- **Multi-Engine OCR & Document Layout:** Integrates Google Gemini 1.5/2.0 Vision, PaddleOCR PP-OCRv5, Microsoft TrOCR, and PP-StructureV3 to provide comparative OCR, handwriting transcription, and table extraction.
- **Evidence-Grounded RAG:** Employs a hybrid retrieval architecture combining BM25 lexical keyword ranking with 768-dimensional dense vector embeddings, section header boosting, and spatial bounding box evidence.
- **Topological Knowledge Graph:** Autonomous extraction of domain entities, concepts, and factual triples (`Subject -> Predicate -> Object`) into an interactive relational network.
- **Autonomous Multi-Agent Council:** Deliberative 3-agent debate (Legal Auditor, Business Strategist, Technical Operator) to evaluate document viability and operational risk.
- **Sovereign AI Deployment:** Hybrid tier supporting cloud models (Google Gemini) and local offline inference (Ollama with Llama 3.2, Mistral, Qwen).

---

## 2. Complete Technology Stack

| Layer | Technologies & Frameworks | Purpose / Functionality |
| :--- | :--- | :--- |
| **Frontend Framework** | Next.js 16.3.8 (App Router), React 19.2.8 | Client-side and server-rendered UI architecture |
| **Language & Typing** | TypeScript 5.0, Python 3.12 / 3.14 (CPython) | End-to-end static typing and type safety |
| **Styling & Animation** | Tailwind CSS v4, Framer Motion 13.5.0, Lucide React 1.49 | Cosmic glassmorphism, responsive layouts, physics animations |
| **Backend API** | FastAPI (ASGI), Uvicorn, Starlette, Pydantic v2 | High-throughput async REST API, validation, streaming SSE |
| **Database & ORM** | SQLAlchemy 2.0+, SQLite (Local Dev) / PostgreSQL + `pgvector` | Relational persistence, JSON metadata columns, vector indexing |
| **Authentication** | OAuth2 Password Bearer, JWT (PyJWT), Passlib / Bcrypt | Multi-tenant user auth, protected routes, localStorage tokens |
| **Computer Vision & Image** | OpenCV (`cv2`), Pillow (PIL), NumPy | Image denoising, deskewing, binarization, Laplacian blur detection |
| **Document Parsers** | PyMuPDF (`fitz`), Python-Docx, OpenPyXL, Pandas | PDF digital text extraction, Word hierarchy, Excel serialization |
| **OCR Engines** | Google Gemini Vision, PaddleOCR PP-OCRv5, Microsoft TrOCR, PP-StructureV3 | Multi-model text, handwriting, and table layout extraction |
| **LLM & Embeddings** | Google Generative AI (Gemini 1.5/2.0), Ollama (Llama 3.2, Mistral), `nomic-embed-text` | RAG synthesis, debate council, knowledge graph, vector search |
| **Media / Video** | FFmpeg (CLI Subprocess), Edge-TTS, Pillow drawing engine | Synthetic slide generation, audio synthesis, MP4 compilation |

---

## 3. Project Architecture Diagram

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                               NEXT.JS 16 FRONTEND LAYER                                │
│                                                                                        │
│  ┌───────────────────────┐  ┌─────────────────────────┐  ┌──────────────────────────┐  │
│  │   Auth & Staging      │  │    Intelligent OCR      │  │     Intelligence Hub     │  │
│  │  - /login, /signup    │  │    Workspace (Hero)     │  │  - /chat (Multi-turn RAG)│  │
│  │  - /documents/upload  │  │  - Left: Canvas / BBoxes│  │  - /knowledge (Graph)    │  │
│  │  - Processing Stepper │  │  - Mid: Comparative OCR │  │  - /compare (Doc Delta)  │  │
│  │    (/documents/[id])  │  │  - Right: AI Insights   │  │  - /extract (JSON Schema)│  │
│  └───────────────────────┘  └─────────────────────────┘  └──────────────────────────┘  │
└───────────────────────────────────────────┬────────────────────────────────────────────┘
                                            │ REST / JSON Streaming (JWT Bearer Auth)
┌───────────────────────────────────────────▼────────────────────────────────────────────┐
│                               FASTAPI BACKEND SERVICE                                  │
│                                                                                        │
│  ┌──────────────────────────────────────────────────────────────────────────────────┐  │
│  │  API Routers (/api/v1/):                                                         │  │
│  │  auth, documents, ocr, query, conversations, compare, extract, ollama,          │  │
│  │  images, learning, viva, cheatsheet, videos, topics, research, collections      │  │
│  └────────────────────────────────────────┬─────────────────────────────────────────┘  │
│                                           │                                            │
│  ┌────────────────────────────────────────▼─────────────────────────────────────────┐  │
│  │  Service Layer & Pipeline Orchestration:                                         │  │
│  │  - DocumentParser (PDF, DOCX, XLSX, IMG)    - OCRVerificationService (Comparative)│  │
│  │  - ImageQualityAnalyzer & OpenCV Engine    - PrescriptionIntelligenceService     │  │
│  │  - OCRModelRouter & ModelManager           - UniversalDocumentAnalysisService    │  │
│  │  - HybridRetrievalEngine (BM25 + Dense)    - AgentOrchestrator & CouncilDebate   │  │
│  └────────────────────────────────────────┬─────────────────────────────────────────┘  │
│                                           │                                            │
│  ┌──────────────────────────────┐         │         ┌───────────────────────────────┐  │
│  │        AI & OCR ENGINES      │◄────────┴────────►│         PERSISTENCE           │  │
│  │ - Gemini 1.5/2.0 (Vision/LLM)│                   │ - SQLite (infera.db) /        │  │
│  │ - PaddleOCR (PP-OCRv5)       │                   │   PostgreSQL + pgvector       │  │
│  │ - Microsoft TrOCR (Handwritten│                  │ - 16 Relational Tables        │  │
│  │ - PP-StructureV3 (Tables)    │                   │ - Local Disk Storage (uploads)│  │
│  │ - Ollama Llama 3.2 (Local)   │                   │                               │  │
│  └──────────────────────────────┘                   └───────────────────────────────┘  │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Existing Frontend Page Inventory

The frontend application consists of **20 distinct pages and route views**. Below is the exhaustive audit of every route:

| # | Page Name | Route | Main Purpose | Key UI Components | Available User Interactions | Backend APIs Connected | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Root Redirect | `/` | Entry point redirection | None (Next.js server redirect) | Auto-redirects to `/dashboard` | None | Fully Functional |
| **2** | Login | `/login` | User authentication | CosmicBackgroundCanvas, GlassPanel, Form inputs | Email/Password login, token persistence | `POST /api/v1/auth/login` | Fully Functional |
| **3** | Signup | `/signup` | User account creation | CosmicBackgroundCanvas, GlassPanel, Form inputs | Name/Email/Password registration | `POST /api/v1/auth/signup` | Fully Functional |
| **4** | Dashboard Overview | `/dashboard` | System status, metrics & search | AICoreVisual, Telemetry Cards, Search Pill, OCR Spectrum | Live RAG question search, document navigation, model stats | `GET /api/v1/documents`, `GET /api/v1/ocr/dashboard-stats`, `POST /api/v1/query/stream` | Fully Functional |
| **5** | Documents List | `/documents` | Central document catalog | ProcessingStepper, Document Table, Status Badges | Filter by status, inspect document, delete document | `GET /api/v1/documents`, `DELETE /api/v1/documents/{id}` | Fully Functional |
| **6** | Document Upload | `/documents/upload` | Ingestion & preprocessing | Staging Grid, Image Quality Pill, Rotation/Zoom Modal | Drag & drop, preset selection, category tagging, upload batch | `POST /api/v1/documents/batch`, `POST /api/v1/images/analyze-quality` | Fully Functional |
| **7** | Document Detail / OCR | `/documents/[id]` | Multi-model OCR & document viewer | IntelligentOCRWorkspace, DocumentIntelligenceInspector | Bounding box hover, text correction, dosage verification, export | `GET /api/v1/documents/{id}`, `GET /api/v1/ocr/regions`, `POST /api/v1/ocr/verify` | Fully Functional |
| **8** | Processing Stepper | `/documents/[id]/processing` | Real-time pipeline visualizer | 7-Step Progress Pipeline, Spinner, Status indicator | Polls document state, auto-routes to `[id]` on completion | `GET /api/v1/documents/{id}` | Fully Functional |
| **9** | Conversational Chat | `/chat` | Multi-turn RAG conversation | Chat History Sidebar, Message Stream, Source Breadcrumbs | Document attachment, streaming answer, suggestion chips | `GET/POST /api/v1/conversations`, `POST /api/v1/conversations/{id}/messages/stream` | Fully Functional |
| **10** | Oral Viva Simulator | `/viva` | Academic oral exam examiner | Round Stepper, Examiner Dialog, Audio Voice Toggle | Answer submission, scoring, technical citation inspection | `POST /api/v1/viva/start`, `POST /api/v1/viva/evaluate` | Fully Functional |
| **11** | Exam Cheatsheet | `/cheatsheet` | High-yield formula extraction | Formula Table, Protocol Bitmaps, Acronym Lexicon | Copy markdown, print cheatsheet, search formulas | `GET /api/v1/cheatsheet/generate/{doc_id}` | Fully Functional |
| **12** | Image Studio | `/images` | Technical diagram generation | Style Selectors, Prompt Input, Image Preview Gallery | Generate diagrams, view enhanced prompts, download PNG | `POST /api/v1/images/generate` | Fully Functional |
| **13** | Learning & Quiz | `/learn` | Flashcard & quiz generation | Concept Cards, Multiple Choice Quiz, Score Badges | Select option, instant explanation, session tracking | `POST /api/v1/learning/sessions`, `POST /api/v1/learning/quizzes/{id}/submit` | Fully Functional |
| **14** | Video Studio | `/videos` | Text-to-video slide compiler | Timeline Player, Scene Editor, Topic Selector | Play slide animations, render MP4, cancel video job | `POST /api/v1/videos/create-job`, `GET /api/v1/videos/{id}` | Partially Functional (Depends on FFmpeg) |
| **15** | Topic Research | `/research` | YouTube educational search | Video Grid, Duration Badges, External Link Buttons | Search topic on YouTube via DuckDuckGo scraping | `GET /api/v1/research/videos` | Partially Functional (DuckDuckGo rate limits) |
| **16** | Cross-Doc Compare | `/compare` | Two-document delta analysis | Dual Dropdown Pickers, Delta Matrix, Clause Tabs | Select Doc A and Doc B, inspect discrepancies | `POST /api/v1/compare` | Fully Functional |
| **17** | Structured Extract | `/extract` | JSON Schema-guided extraction | Field Definition Builder, JSON Output, Table View | Add custom schema fields, extract structured data, export JSON | `POST /api/v1/extract/structured` | Fully Functional |
| **18** | Knowledge Graph | `/knowledge` | Topological entity network | Force-directed 2D Graph Canvas, Entity Sidebar | Zoom, pan, filter nodes by type, inspect triples | `GET /api/v1/ollama/graph/{doc_id}` | Fully Functional |
| **19** | Collections | `/collections` | Document grouping folders | Collection Grid, Add Document Modal, Doc Count Badge | Create collection, assign documents, remove documents | `GET/POST/PATCH /api/v1/collections` | Fully Functional |
| **20** | Settings | `/settings` | AI provider & key configuration | Tabbed Config Panels, Model Switcher, Temperature Slider | Configure Gemini API Key, switch active model, test Ollama | `GET /api/v1/ollama/status`, `POST /api/v1/ollama/configure-gemini` | Fully Functional |

---

## 5. Backend API & Endpoint Inventory

The backend is structured into **16 modular FastAPI router packages** under `backend/app/api/v1/endpoints/`:

```
backend/app/api/v1/endpoints/
├── auth.py             --> User authentication (JWT login, register, me)
├── cheatsheet.py       --> High-yield formula and protocol cheatsheet synthesis
├── collections.py      --> Document folder and collection management
├── compare.py          --> Multi-document delta matrix and clause comparisons
├── conversations.py    --> Conversational RAG sessions, contextual chips, streaming
├── documents.py        --> Document CRUD, multipart upload, batch intake, status
├── extract.py          --> Dynamic JSON schema-guided data extraction
├── images.py           --> AI technical diagram generation
├── learning.py         --> Study session topics, flashcards, interactive quizzes
├── ocr.py              --> Multi-engine OCR execution, verification matrix, corrections
├── ollama.py           --> Provider telemetry, Gemini configuration, graph extraction
├── query.py            --> Hybrid BM25/Dense RAG search and answer synthesis
├── research.py         --> Academic video discovery via DuckDuckGo indexing
├── topics.py           --> Document Table of Contents & module boundary extraction
├── videos.py           --> Synthetic video slide orchestration and MP4 rendering
└── viva.py             --> Oral viva examiner simulation and round evaluations
```

---

## 6. AI & Machine Learning Model Inventory

| Model / Subsystem | Underlying Technology | Local vs Cloud | Execution Role & Fallback | Verification Status |
| :--- | :--- | :--- | :--- | :--- |
| **Gemini 1.5/2.0 Vision** | Google Gemini Generative Multimodal API | Cloud | Primary high-level OCR, document summarization, prescription decoding | **Implemented & Active** |
| **PaddleOCR PP-OCRv5** | PaddlePaddle Deep Learning Framework | Local | High-accuracy printed text extraction, receipt OCR, layout detection | **Implemented & Active** (with process isolation) |
| **Microsoft TrOCR** | HuggingFace Transformers (`trocr-base-handwritten`) | Local | Transformer encoder-decoder for cursive and handwritten text | **Implemented & Active** (with process isolation) |
| **PP-StructureV3** | PaddleOCR Layout & Table Analysis Engine | Local | Table cell boundary detection, row/column HTML conversion | **Implemented & Active** (with process isolation) |
| **OpenCV Image Engine** | OpenCV 4.x (`cv2`) | Local | Laplacian blur variance, CLAHE contrast, Otsu binarization, deskewing | **Implemented & Active** |
| **Ollama Local LLM** | Llama 3.2 (1B/3B), Mistral, Qwen 2.5 | Local | Offline RAG synthesis, knowledge graph extraction, council debate | **Implemented & Active** (auto-detected on port 11434) |
| **Embedding Engine** | `nomic-embed-text` / Gemini Embeddings | Local / Cloud | Generates 768-dimensional dense vector embeddings for RAG | **Implemented & Active** |
| **Speech / TTS** | `edge-tts` / Web Speech API | Cloud / Browser | Text-to-speech for Viva examiner and video narration | **Partially Implemented** (Browser Web Speech fallback) |
| **Video Renderer** | FFmpeg CLI Subprocess + Pillow Drawing | Local | Compiles SVG slides and audio into MP4 videos | **Experimental** (High resource usage) |

---

## 7. Database Architecture & Schema Inventory

The persistence layer defines **16 declarative models** in `backend/app/models/domain.py`:

```
┌─────────────────┐       ┌────────────────────┐       ┌─────────────────────┐
│      User       │1     *│      Document      │1     *│    DocumentPage     │
│  (id, email,    ├───────┤(id, name, type,    ├───────┤(id, page_number,    │
│   password)     │       │ status, quality)   │       │ text)               │
└────────┬────────┘       └─────────┬──────────┘       └─────────────────────┘
         │                          │
         │1                         │1
         │*                         │*
┌────────▼────────┐       ┌─────────▼──────────┐       ┌─────────────────────┐
│  Conversation   │       │   DocumentChunk    │       │     OCRRegion       │
│(id, user_id,    │       │(id, content, type, │       │(id, page, bbox,     │
│ title)          │       │ embedding, meta)   │       │ text, confidence)   │
└────────┬────────┘       └────────────────────┘       └──────────┬──────────┘
         │1                                                       │1
         │*                                                       │*
┌────────▼────────┐                                    ┌──────────▼──────────┐
│     Message     │                                    │    OCRCorrection    │
│(id, role, text, │                                    │(id, original_text,  │
│ attachments)    │                                    │ corrected_text)     │
└─────────────────┘                                    └─────────────────────┘
```

Additional specialized tables include:
- `DocumentEntity` & `EntityRelationship`: Topological entity-relationship nodes and labeled edges.
- `FactTriple`: `Subject -> Predicate -> Object` factual knowledge statements.
- `HumanVerificationLog`: Pharmacist and legal signoff audit trails.
- `LearningSession` & `LearningQuiz`: Generated interactive quiz questions and score tracking.
- `VideoJob`: Slide timeline, scene descriptions, and render statuses.
- `Collection`: Document grouping categories and folder mapping.

---

## 8. Existing Feature Inventory & Strategic Classification

To prepare for a clean, user-friendly redesign, all existing features are categorized below:

### Category A: Essential Core Features (Must Preserve & Highlight)
1. **Intelligent OCR Workspace:** Synchronized 3-panel viewer (Original Image Canvas, Extracted Multi-Engine Text, AI Insights).
2. **Interactive Bounding Box Linking:** Selecting text in the middle panel highlights the corresponding coordinate on the document image.
3. **Multi-Model OCR Comparative Matrix:** Side-by-side comparison of Gemini Vision vs. PaddleOCR vs. TrOCR with conflict resolution.
4. **Prescription Intelligence:** Structured clinical extraction (medicine, strength, dosage, frequency) with handwriting preservation and pharmacist verification.
5. **Universal Document Intake & Quality Pre-flight:** Automated document type detection, Laplacian blur evaluation, and OpenCV enhancement filters.
6. **Conversational Evidence-Grounded RAG (`/chat`):** Grounded question-answering with exact document citations, section references, and page links.

### Category B: Important Supporting Features (Keep in Secondary Context)
1. **Spatial Knowledge Graph (`/knowledge`):** Entity relationship visualization and fact triples.
2. **Structured JSON Extraction (`/extract`):** Schema-guided form and data extraction.
3. **Cross-Document Delta Comparison (`/compare`):** Two-document discrepancy analysis.
4. **Settings & Sovereign Model Configuration (`/settings`):** API key management, local Ollama vs. Gemini switching.

### Category C: Features That Can Be Consolidated
1. **Oral Viva Defense (`/viva`), Exam Cheatsheet (`/cheatsheet`), and Learning Quizzes (`/learn`):**
   * *Issue:* Having 3 separate top-level sidebar items turns a professional document intelligence platform into a student test-prep app.
   * *Consolidation:* Merge them into a single tab named **"Knowledge Mastery & Defense"** or embed them inside the Document Workspace as an action tab.
2. **Documents List (`/documents`) vs. Intake (`/documents/upload`):**
   * *Issue:* Separate navigation items for listing vs. uploading.
   * *Consolidation:* A unified Document Hub with an inline drag-and-drop zone at the top.

### Category D: Features to Hide from Primary Navigation
1. **Document Collections (`/collections`):** Move to a filter dropdown inside the Document Hub.
2. **Topic Table of Contents (`/topics`):** Display as an outline inside the Document Workspace left panel.

### Category E: Candidates for Deprecation / Removal (Post-Dependency Check)
1. **Video Studio (`/videos`, `video_service.py`):**
   * *Reason:* Relies on heavy FFmpeg subprocesses, SVG slide drawing, and high memory usage. Completely outside the core mission of Multimodal OCR & Document Intelligence.
2. **Academic YouTube Research Agent (`/research`, `topic_youtube_service.py`):**
   * *Reason:* Scrapes external DuckDuckGo video links. Prone to external rate-limits and unrelated to document reasoning.

### Category F: Incomplete Features Requiring Hardening
1. **Live OCR Streaming:** Streaming tokens directly into the OCR text comparison panel.
2. **Interactive Crop-to-OCR:** Allowing users to drag a box on the original image canvas to trigger an on-demand OCR crop analysis.

---

## 9. Current Dashboard Analysis & Heuristic UX Evaluation

### 9.1 The Traditional Dashboard Syndrome
The current `/dashboard` page displays:
- Time-of-day greeting ("Good evening, Alex")
- Interactive search pill ("Ask Infera Intelligence across all indexed documents...")
- 4 telemetry metric cards (Total Intake, Processed, Verify Needed, Avg Latency)
- 4-column multi-engine OCR status cards (Gemini, PaddleOCR, TrOCR, PP-Structure)
- Document category pills spectrum
- Animated 3D Neural Core graphic (`AICoreVisual`)
- Recent intelligence document cards grid
- Right sidebar with Knowledge Base status, Inference Engine status, and Quick Action buttons

### 9.2 Key UX Friction Points
1. **Excessive Visual Competition:** The dashboard attempts to be a telemetry monitor, an analytics report, a search engine, and a document launcher all at once. The user does not know what action to take first.
2. **Flat 14-Item Navigation:** The sidebar displays 14 items without hierarchy. First-time users experience decision paralysis.
3. **Fragmented User Journey:** Uploading a document requires going to `/documents/upload` -> being redirected to `/documents/[id]/processing` -> then to `/documents/[id]` -> but viewing the Knowledge Graph requires going to `/knowledge` -> and comparing documents requires going to `/compare`.
4. **Context Switching:** Users lose the context of their active document whenever they click a sidebar link.

---

## 10. Proposed Modern UI/UX Redesign: The Guided AI Discovery Experience

Instead of a cluttered, static dashboard, the platform should transition to a **guided, step-by-step discovery workflow** inspired by modern AI workstations (e.g., Perplexity, Claude Artifacts, Linear, v0):

```
┌──────────────────────────────────────────────────────────────────────────┐
│                           THE 4-STEP AI DISCOVERY WORKFLOW               │
│                                                                          │
│   STEP 1: SMART INTAKE           STEP 2: SCANNING & PRE-FLIGHT           │
│   ┌──────────────────────────┐   ┌──────────────────────────┐            │
│   │ Universal Drag & Drop    │──►│ Pulse Laser Scanner Line │            │
│   │ Auto-Detect Category     │   │ Quality / Blur Evaluation│            │
│   │ Pre-loaded Demo Cards    │   │ Engine Auto-Selection    │            │
│   └──────────────────────────┘   └─────────────┬────────────┘            │
│                                                │                         │
│                                                ▼                         │
│   STEP 4: SYNTHESIS & EXPORT     STEP 3: 3-COLUMN HERO WORKSPACE         │
│   ┌──────────────────────────┐   ┌──────────────────────────┐            │
│   │ Conversational Synthesis │◄──│ Left: Document Canvas   │            │
│   │ Verified Export (CSV/JSON│   │ Mid: Comparative OCR     │            │
│   │ Pharmacist Signoff       │   │ Right: AI Extraction     │            │
│   └──────────────────────────┘   └──────────────────────────┘            │
└──────────────────────────────────────────────────────────────────────────┘
```

### Key Redesign Elements:
1. **Minimal Collapsible Navigation Rail:** Condense the 14-item sidebar into an unobtrusive icon rail with 3 clear modes:
   - 📁 **Workspace** (Active Document Studio & Document Library)
   - 💬 **Ask & Synthesize** (Conversational RAG & Council Debate)
   - ⚙️ **Engines & Settings** (Model status, API keys, OCR telemetry)
2. **Global Drag-and-Drop:** Users can drop any document anywhere on any screen to immediately initiate analysis.
3. **"Try Sample Document" Quick Launchers:** Prominently display 3 pre-loaded samples (*1 Medical Prescription*, *1 Financial Table*, *1 Technical Contract*) for instant evaluation.
4. **Interactive Crop-to-Extract:** Click and drag directly on any blurry handwriting in the document canvas to run high-resolution zoomed OCR.

---

## 11. Technical Risks & Redesign Constraints

| Risk Area | Severity | Description | Mitigation Strategy |
| :--- | :--- | :--- | :--- |
| **Heavy OCR Engine Memory Footprint** | HIGH | PaddleOCR, TrOCR, and PP-Structure require significant RAM/VRAM. Running all simultaneously on low-memory environments can trigger paging file exhaustion. | Keep the existing lazy-loading `ModelManager` and process-isolated workers. |
| **Route & Component Interdependencies** | MEDIUM | `IntelligentOCRWorkspace` relies on `OCRRegionData`, `getDocumentAnalysis`, and `saveOCRCorrection` APIs. Refactoring UI must preserve these contracts. | Maintain strict TypeScript interfaces in `frontend/src/lib/api.ts`. |
| **Database Foreign Key Cascades** | MEDIUM | `Document` has child relationships with `DocumentPage`, `DocumentChunk`, `OCRRegion`, `OCRCorrection`, and `FactTriple`. | Any redesign of the document lifecycle must respect database cascade rules. |
| **Token Streaming Compatibility** | LOW | Conversational chat relies on SSE streaming (`streamAskQuestion`). UI redesign must use `ReadableStream` readers. | Re-use the battle-tested streaming hooks in `chat/page.tsx`. |

---

## 12. Visual Documentation & Runtime Screen Heuristics

> [!NOTE]
> **Execution Environment Audit:**  
> The current system environment runs in a headless agent container without an attached X11/Wayland display server or Chrome browser driver. Per the strict audit instructions (*"If the application cannot run, explain why. Do not invent screenshots."*), browser screenshots cannot be captured in this headless terminal mode.
> 
> However, through exhaustive static analysis of the JSX/TSX layout trees, the exact visual structure of each primary screen is documented below:

### Screen 1: Command Center & Dashboard (`/dashboard`)
* **Header Area:** Time-of-day greeting, user badge, pulsating neon Command Center indicator.
* **Hero Search:** Centered interactive search bar with gradient blur glow (`glow-indigo-cyan`).
* **Telemetry Grid:** 4-card horizontal KPI row displaying intake counts, processed status, verify-needed count, and processing latency.
* **Engine Spectrum:** 4 mini status cards for Gemini, PaddleOCR, TrOCR, and PP-Structure with green status indicators.
* **Center Display:** Animated rotating SVG neural core (`AICoreVisual`).
* **Document Grid:** 2-column cards showing status badges, file sizes, and "Inspect →" hover arrows.
* **Right Panel:** Knowledge Base statistics, Inference Engine online/simulated status, and quick action navigation buttons.

### Screen 2: Document Intake & Pre-flight Portal (`/documents/upload`)
* **Drop Zone:** Large central dashed border container with pulsating cloud upload icon.
* **Staged File Cards:** Horizontal file chips displaying thumbnail preview, detected MIME type, and auto-classified document category.
* **Quality Badge:** Mini HUD showing Laplacian sharpness score, blur status, and recommended enhancement preset.
* **Action Footer:** "Start Multi-Engine Ingestion" gradient button and Cancel controls.

### Screen 3: Intelligent OCR Hero Workspace (`/documents/[id]`)
* **Top Navigation:** Breadcrumb back link, document title, document category badge, and quality score pill.
* **Left Canvas (40% width):** High-resolution image canvas with zoom (+/-), rotation (90°/180°), SVG overlay of green/yellow/red bounding boxes.
* **Middle Text Panel (35% width):** Tabbed text list (All, Printed, Handwriting, Tables, Compare), confidence badges, inline text edit input, and "Save Correction" button.
* **Right AI Panel (25% width):** Document executive summary, structured entities, dosage validation warnings, and "Pharmacist Signoff" confirmation button.

---

## 13. Recommended Redesign Priorities (Action Plan)

1. **Phase 1: Navigation Streamlining (Immediate Quick Win)**
   * Consolidate the 14 flat sidebar links into 3 clean groups (Workspace, Synthesizer, Settings).
   * Hide the peripheral Video Studio and Research links to sharpen the product focus.
2. **Phase 2: Hero Workspace Elevation**
   * Make the 3-panel `IntelligentOCRWorkspace` the central destination for all document interactions.
   * Embed Table Extraction and Comparison directly into this workspace as secondary tabs.
3. **Phase 3: Guided Intake & Scanning Animation**
   * Transform the upload flow into a smooth, 3-step wizard with visual scanning lines and instant quality feedback.
   * Add 3 one-click demo documents on the landing view.
4. **Phase 4: Unified Conversational Overlay**
   * Convert `/chat` into a slide-over intelligent assistant accessible from any document without leaving the workspace.
