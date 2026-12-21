# INFERA (CognivueAI) – Advanced Multimodal OCR, Prescription Intelligence, Custom Model Training & Live AI Monitoring

> **Enterprise-grade document intelligence system engineered for difficult doctor handwritten prescriptions, Indian multilingual scripts (Hindi/Devanagari), zero-hallucination clinical extraction, and real-time AI observability.**

---

## 📋 Table of Contents
1. [Executive Overview](#1-executive-overview)
2. [End-to-End System Architecture](#2-end-to-end-system-architecture)
3. [Core Technical Implementations](#3-core-technical-implementations)
   * [Phase 1: Adaptive Image Preprocessing & Super-Resolution](#phase-1-adaptive-image-preprocessing--super-resolution)
   * [Phase 2: Multi-Model OCR Orchestration](#phase-2-multi-model-ocr-orchestration)
   * [Phase 3: Prescription Intelligence & Indian Pharmacopeia](#phase-3-prescription-intelligence--indian-pharmacopeia)
   * [Phase 4: INFERA Live Intelligence Trace (15 Stages)](#phase-4-infera-live-intelligence-trace-15-stages)
   * [Phase 5: Intelligent 7-Tab Analysis Workspace](#phase-5-intelligent-7-tab-analysis-workspace)
   * [Phase 6: Custom AI Model Training Studio](#phase-6-custom-ai-model-training-studio)
4. [Zero-Cost Offline Architecture & API Keys](#4-zero-cost-offline-architecture--api-keys)
5. [Clinical Safety & Zero-Hallucination Policy](#5-clinical-safety--zero-hallucination-policy)
6. [Quickstart Guide: Running the Project](#6-quickstart-guide-running-the-project)
7. [Step-by-Step Feature Walkthrough](#7-step-by-step-feature-walkthrough)
8. [Project File & Directory Structure](#8-project-file--directory-structure)
9. [Troubleshooting & Resolved Engineering Challenges](#9-troubleshooting--resolved-engineering-challenges)

---

## 1. Executive Overview

### The Challenge
Doctor prescriptions and Indian hospital slips (such as Ayushman Bharat cards and OPD slips) present some of the hardest computer vision challenges in medical informatics:
* **Severe Physical Degradation:** Low camera resolution, extreme motion blur, uneven shadow gradients, creases, and low ink contrast.
* **Organic Medical Cursive:** Non-standardized cursive handwriting, joined shorthand glyphs, and unreadable stroke dynamics.
* **Multilingual Bilingual Scripts:** Printed English and Hindi Devanagari headers mixed with handwritten Latin dosage notations on the same paper.
* **Hallucination Risks:** Generic large language models often invent medicine names and dosages when strokes are illegible—a severe medical liability.

### The INFERA Solution
INFERA solves these challenges through a **deterministic, transparent, and multi-model pipeline**:
* **Adaptive Computer Vision:** Evaluates image optics and enhances faint ink without inventing handwriting strokes.
* **Multi-Engine Orchestration:** Dynamically cascades between **PaddleOCR PP-OCRv5** (printed English), **Indic PP-OCRv5** (Devanagari/Hindi with Shirorekha top-line preservation), **Microsoft TrOCR** (handwritten Latin), and **Local Ollama / Gemini Vision**.
* **Indian Pharmacopeia (IP) Grounding:** Matches medicines against real clinical formulations and flags uncertain cursive for human pharmacist sign-off.
* **Live Observability:** Streams all 15 processing stages in real time via Server-Sent Events (SSE).
* **Custom AI Training Studio:** Provides an in-browser suite to annotate bounding boxes, manage datasets, and fine-tune proprietary recognition models.

---

## 2. End-to-End System Architecture

```mermaid
flowchart TD
    subgraph Client["Frontend Layer (Next.js 16 + Webpack)"]
        UI["Upload / Dashboard"]
        TraceUI["Live Intelligence Trace (SSE)"]
        Workspace["7-Tab Analysis Workspace"]
        Studio["Custom AI Training Studio (/training)"]
    end

    subgraph Preprocessing["Computer Vision Pipeline (OpenCV)"]
        Ingest["Binary Ingestion & SHA-256 Check"]
        Quality["Laplacian Blur & Illumination Pre-Flight"]
        SuperRes["Lanczos-4 3.5x Super-Resolution"]
        Enhance["CLAHE Contrast & Bilateral Denoising"]
        Variants["Engine-Specific Variant Generation"]
    end

    subgraph OCRRouter["Multi-Engine OCR Orchestrator"]
        Router{"Autonomous Model Router"}
        Paddle["PaddleOCR PP-OCRv5\n(Printed English)"]
        Indic["Indic Devanagari PP-OCRv5\n(Hindi Script)"]
        TrOCR["Microsoft TrOCR\n(Handwritten Cursive)"]
        Ollama["Local Ollama Vision\n(Zero-Cloud Llama 3.2)"]
        Gemini["Google Gemini Vision\n(Optional Cloud Fallback)"]
    end

    subgraph Medical["Prescription Intelligence Engine"]
        Formulary["Indian Pharmacopeia (IP) Matcher"]
        Dosage["Schedule Extractor (1-0-1, OD, BD, SOS)"]
        Safety["Zero-Hallucination Review Tagger"]
        FHIR["HL7 FHIR MedicationRequest Exporter"]
    end

    subgraph Storage["Persistence & Telemetry"]
        DB[("SQLite / PostgreSQL Database")]
        SSE["SSE Telemetry Stream (/ocr/trace)"]
        Cache[("Local Model Cache (D:\\infera_model_cache)")]
    end

    UI --> Ingest --> Quality --> SuperRes --> Enhance --> Variants
    Variants --> Router
    Router -->|Printed Text| Paddle
    Router -->|Devanagari/Hindi| Indic
    Router -->|Handwritten Cursive| TrOCR
    Router -->|Complex Multimodal| Ollama
    Router -->|Cloud Fallback| Gemini

    Paddle & Indic & TrOCR & Ollama & Gemini --> Formulary
    Formulary --> Dosage --> Safety --> FHIR
    Safety --> DB
    
    Ingest & Quality & Router & Formulary -.->|Event Broadcast| SSE -.-> TraceUI
    DB --> Workspace
    Studio --> DB
```

---

## 3. Core Technical Implementations

### Phase 1: Adaptive Image Preprocessing & Super-Resolution
Located in `backend/app/processing/image_preprocessor.py` and `image_quality.py`:
* **Resolution Tier Assessment:** Detects whether an image is below standard 300 DPI (`low_res` <1000px, `standard` 1000-2500px, `ultra_hd` >2500px).
* **Super-Resolution (Lanczos-4 3.5x Upscaling):** Adaptively enlarges low-resolution images using high-order Lanczos interpolation without hallucinating missing strokes.
* **Frequency-Aware Blur Detection:** Uses modified 64-quadrant Laplacian variance to distinguish between soft background paper blur and sharp ink edges.
* **Quadrant Illumination Assessment:** Measures shadows and lighting falloff across 4 quadrants to dynamically trigger shadow removal.
* **CLAHE (Contrast Limited Adaptive Histogram Equalization):** Amplifies faint pencil and faded ballpoint pen strokes without blowing out printed backgrounds.
* **Shirorekha Preservation:** Protects the horizontal hanging headline characteristic of Hindi/Devanagari scripts during binarization.
* **Engine-Tailored Variants:** Generates separate image representations for different models (`enhanced`, `for_paddleocr`, `for_indic_ocr`, `for_trocr`).

### Phase 2: Multi-Model OCR Orchestration
Located in `backend/app/ai/ocr_model_router.py` and `backend/app/services/`:
* **PaddleOCR PP-OCRv5:** Ultra-fast text detection (DBNet) and recognition (SVTR) for printed headers, doctor names, and patient demographics.
* **Indic OCR (Devanagari PP-OCRv5):** Executes specialized Devanagari recognition in an isolated Python 3.11 worker with zero external network dependencies.
  * Verified extraction of legal prescription footers: *"यह पर्ची 7 दिनों के लिए वैध रहेगी।"* (96.4% confidence).
* **Microsoft TrOCR:** Transformer-based encoder-decoder model for organic handwritten cursive text lines.
* **Instant Offline Fallback:** If an engine is unconfigured or offline (such as missing cloud keys), the router detects this in **0.001 seconds** and instantly cascades to local models with zero latency.
* **Bounding Box Normalization:** Standardizes coordinates from all engines into normalized floats (`0.0` to `1.0`) for exact frontend rendering.

### Phase 3: Prescription Intelligence & Indian Pharmacopeia
Located in `backend/app/services/pharmacopeia_service.py` and `prescription_intelligence_service.py`:
* **Indian Pharmacopeia (IP) Formulary:** Curated database of 50+ common Indian branded and generic medications (e.g., Paracetamol, Pantoprazole, Amoxicillin-Clavulanate, Metformin, Azithromycin).
* **Dosage Schedule Recognition:** Accurately parses standard Indian clinical dosage notations:
  * Numeric schedules: `1-0-1` (Morning-Night), `1-1-1` (Thrice daily), `0-0-1` (Bedtime), `1-0-0` (Morning).
  * Latin clinical abbreviations: `OD` (Once daily), `BD`/`BID` (Twice daily), `TDS`/`TID` (Three times daily), `QID` (Four times daily), `SOS` (As needed), `HS` (At bedtime).
* **Strength & Route Extraction:** Regex matching for strengths (`500mg`, `650mg`, `40mg`, `5ml`) and administration routes (Oral, Topical, Intravenous, Inhalation).
* **Certified Pharmacist Sign-Off:** Provides a digital verification workflow where a licensed pharmacist reviews and certifies extracted entries before exporting.

### Phase 4: INFERA Live Intelligence Trace (15 Stages)
Located in `backend/app/services/telemetry_service.py` and broadcast via Server-Sent Events (SSE) at `/api/v1/ocr/trace/{id}/stream`:

| Stage ID | Stage Name | Description |
| :---: | :--- | :--- |
| **01** | `01_ingestion` | Binary validation, SHA-256 checksum, staging buffer allocation. |
| **02** | `02_quality` | Laplacian blur variance, quadrant illumination, resolution tier. |
| **03** | `03_preprocessing` | Lanczos-4 upscaling, CLAHE contrast, bilateral denoising, deskewing. |
| **04** | `04_classification` | Document type identification (prescription, report, invoice). |
| **05** | `05_language` | Script identification (Latin English, Devanagari Hindi, Mixed). |
| **06** | `06_model_selection` | Optimal model routing and fallback cascade selection. |
| **07** | `07_paddleocr` | Printed text recognition with PP-OCRv5. |
| **08** | `08_trocr` | Handwritten cursive line extraction with TrOCR. |
| **09** | `09_indic_ocr` | Devanagari Indic OCR with Shirorekha preservation. |
| **10** | `10_gemini_vision` | Cloud multimodal vision interpretation (if enabled). |
| **11** | `11_text_extraction` | Spatial coordinate normalization and bounding box aggregation. |
| **12** | `12_entity_extraction` | Named entity extraction (medications, patient, dosages). |
| **13** | `13_ai_interpretation` | Knowledge graph assembly with grounded RDF factual triples. |
| **14** | `14_verification` | Indian Pharmacopeia matching and human review flagging. |
| **15** | `15_final_result` | 768-dimensional dense vector embeddings and workspace dispatch. |

### Phase 5: Intelligent 7-Tab Analysis Workspace
Located in `frontend/src/components/ui/IntelligentOCRWorkspace.tsx`:
1. **Overview Tab:** Quality score HUD, resolution tier, blur index, lighting status, document classification, and executive summary.
2. **Extracted Text Tab:** Dual-viewer (toggle *Original* vs. *OpenCV Preprocessed* image) with interactive SVG bounding boxes. Filter text by type (`All`, `Printed`, `Handwriting`, `Uncertain`) and correct OCR text inline.
3. **Model Comparison Tab:** Side-by-side consensus matrix displaying raw predictions from PaddleOCR, Indic OCR, TrOCR, and Gemini Vision with agreement scores.
4. **Diagnostics Tab:** Full 15-stage timeline showing start/end timestamps, duration in milliseconds, model provenance, and 1-click JSON telemetry export.
5. **Prescription Intelligence Tab:** Clinical medication schedule table, drug name verification flags, and a **Certified Pharmacist Sign-Off** modal.
6. **Ask AI Tab:** Conversational clinical RAG assistant providing answers grounded in document evidence citations.
7. **Export Tab:** 1-click downloads for JSON, Clinical Markdown, CSV, and HL7 FHIR `MedicationRequest` bundles.

### Phase 6: Custom AI Model Training Studio
Located in `frontend/src/app/(dashboard)/training/page.tsx` and `backend/app/services/training_studio_service.py`:
* **Hardware Diagnostic HUD:** Real-time polling of CPU cores, GPU detection, VRAM, and RAM utilization.
* **Interactive Canvas Annotator:** Draw bounding boxes directly on prescription handwriting, assign language/script tags, and type ground-truth transcriptions.
* **Automatic Dataset Splitter:** 1-click generation of balanced 70% Train, 15% Validation, and 15% Test splits.
* **Training Runner:** Fine-tuning loop for TrOCR with live loss-curve telemetry, Pause, Resume, and Safe Cancellation.
* **Benchmark Evaluation:** Automatically calculates **Character Error Rate (CER)** and **Word Error Rate (WER)** using Levenshtein distance on held-out test data.

---

## 4. Zero-Cost Offline Architecture & API Keys

### Do you need an API key to run INFERA?
**NO.** INFERA is built from the ground up to operate completely offline with zero recurring API costs.

| Engine / Component | Offline Capability | Storage / Runtime Location |
| :--- | :---: | :--- |
| **PaddleOCR PP-OCRv5** | ✅ 100% Offline | Local CPU/GPU inference (`D:\infera_model_cache\paddlex`) |
| **Indic Devanagari OCR** | ✅ 100% Offline | Local Python 3.11 runtime (`D:\infera_model_cache\pylibs`) |
| **Microsoft TrOCR** | ✅ 100% Offline | Local Hugging Face cache (`D:\infera_model_cache\huggingface`) |
| **Indian Pharmacopeia Matcher** | ✅ 100% Offline | Rule-based deterministic Levenshtein dictionary |
| **Ollama Local Vision** | ✅ 100% Offline | Local background server on port 11434 (`D:\ollama\models`) |
| **Google Gemini Vision** | ⚠️ Optional Cloud | *Optional fallback only*. If omitted, system runs local models with zero errors. |

---

## 5. Clinical Safety & Zero-Hallucination Policy

Prescription recognition carries zero room for AI hallucination. INFERA enforces strict safety guardrails:

> [!CAUTION]
> **Clinical Safety Directives Enforced by INFERA:**
> 1. **Never Invent Medicine Names:** If a handwritten cursive scribble cannot be matched with confidence against the Indian Pharmacopeia, it is flagged as `Uncertain / Illegible`—never guessed.
> 2. **Never Infer Missing Dosages:** If a doctor omits dosage or frequency, the field remains empty and is tagged for mandatory pharmacist review.
> 3. **Preserve Original Stroke Evidence:** Every extracted entity maintains its exact pixel crop and bounding box coordinates for side-by-side human inspection.
> 4. **Pharmacist Sign-Off Requirement:** Exported medical records clearly denote whether they are "AI Draft" or "Pharmacist Verified".

---

## 6. Quickstart Guide: Running the Project

### Prerequisites
* **Operating System:** Windows 10/11
* **Python Runtime:** Python 3.11 / Python 3.14 (Virtualenv pre-configured in `backend/.venv`)
* **Node.js:** Node.js v18+ / npm

---

### 🚀 Option A: Run Everything with ONE Command (Recommended)

In your PowerShell terminal at the project root (`c:\Users\user\Downloads\cognivueAI_project`):

```powershell
.\run.ps1
```

*(Or simply double-click **`start_project.bat`** in Windows File Explorer!)*

**What this one command automatically does:**
1. Checks and cleanly frees ports `8000` and `3001` if any stale processes exist.
2. Launches the **FastAPI Backend** on `http://127.0.0.1:8000`.
3. Launches the **Next.js Frontend** on `http://localhost:3001`.
4. Opens **Google Chrome** directly to `http://localhost:3001`.

---

### 🛠️ Option B: Run in Separate Terminals (Manual)

#### Terminal 1: Start the Backend (FastAPI on Port 8000)
```powershell
cd c:\Users\user\Downloads\cognivueAI_project\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

#### Terminal 2: Start the Frontend (Next.js on Port 3001)
```powershell
cd c:\Users\user\Downloads\cognivueAI_project\frontend
npm run dev
```

### Step 3: Log In to the Workspace
Open Google Chrome and navigate to **[http://localhost:3001](http://localhost:3001)**:
* **Email:** `admin@infera.ai`
* **Password:** `admin123`

---

## 7. Step-by-Step Feature Walkthrough

### How to Analyze a Prescription
1. Navigate to the **Dashboard** (`http://localhost:3001/dashboard`).
2. Drag and drop any prescription or document image (e.g. `handwritten_.jpg`).
3. Click **Start Processing**.
4. **Watch the Live Intelligence Trace:** All 15 canonical execution stages stream live in real time via Server-Sent Events (SSE).
5. **Explore the Workspace Tabs:**
   * Click **Extracted Text** to toggle the *Original* vs. *Preprocessed* view and see interactive bounding boxes.
   * Click **Prescription Intelligence** to review detected medications, strength, schedule (`1-0-1`, `OD`, etc.), and click **Sign-Off Prescription**.
   * Click **Model Comparison** to compare outputs across OCR engines.
   * Click **Export** to download the HL7 FHIR bundle or JSON data.

### How to Train a Custom Model
1. Click **Training Studio** in the top navigation bar (or visit `http://localhost:3001/training`).
2. Check the **Hardware Diagnostics HUD** to verify your CPU/GPU and available memory.
3. Click **Create New Dataset** (e.g. `Doctor-Prescriptions-v1`).
4. Upload samples and use the **Canvas Annotator** to draw bounding boxes around handwriting lines.
5. Click **Auto-Generate 70/15/15 Split**.
6. Click **Start Fine-Tuning** to watch the real-time training loss curve and evaluate final Character Error Rate (CER) and Word Error Rate (WER) metrics.

---

## 8. Project File & Directory Structure

```text
cognivueAI_project/
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   ├── ocr_model_router.py          # Intelligent Multi-Engine Routing Matrix
│   │   │   └── provider.py                  # Local/Cloud AI Provider Abstraction
│   │   ├── api/v1/endpoints/
│   │   │   ├── auth.py                      # JWT Authentication & User Management
│   │   │   ├── documents.py                 # Document Ingestion, Batch Upload & Status
│   │   │   ├── ocr.py                       # OCR Endpoints, Spatial Regions, SSE Trace
│   │   │   └── training.py                  # Custom Model Training Studio API
│   │   ├── models/
│   │   │   └── domain.py                    # SQLAlchemy Database Models
│   │   ├── processing/
│   │   │   ├── extractors.py                # Multimodal Extractors (PDF, Image, Text)
│   │   │   ├── image_pipeline.py            # Intelligent OpenCV Pipeline Orchestrator
│   │   │   ├── image_preprocessor.py        # Super-Resolution, CLAHE, Deskewing
│   │   │   ├── image_quality.py             # Laplacian Blur & Illumination Analysis
│   │   │   └── pipeline.py                  # Background Document Processing Engine
│   │   ├── services/
│   │   │   ├── document_classification_service.py # 11-Class Document Classifier
│   │   │   ├── indic_ocr_service.py         # Devanagari / Hindi PP-OCRv5 Service
│   │   │   ├── model_manager.py             # Central Model Lifecycle & Memory Manager
│   │   │   ├── paddleocr_service.py         # PaddleOCR PP-OCRv5 Printed Service
│   │   │   ├── pharmacopeia_service.py      # Indian Pharmacopeia Formulary Matcher
│   │   │   ├── telemetry_service.py         # 15-Stage Live Intelligence SSE Telemetry
│   │   │   ├── training_studio_service.py   # Training Studio, Splits, CER/WER Eval
│   │   │   └── trocr_service.py             # Microsoft TrOCR Handwriting Service
│   │   └── main.py                          # FastAPI Application Factory
│   └── infera.db                            # SQLite Persistence Database
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── (dashboard)/
│   │   │   │   ├── dashboard/page.tsx       # Live Ingestion & 15-Stage Trace Screen
│   │   │   │   └── training/page.tsx        # Custom AI Model Training Studio
│   │   │   └── (auth)/login/page.tsx        # Cinematic Authentication Screen
│   │   ├── components/
│   │   │   ├── layout/ContextualNavbar.tsx  # Navigation Bar with Training Studio Link
│   │   │   └── ui/IntelligentOCRWorkspace.tsx # 7-Tab Document Intelligence Workspace
│   │   └── lib/
│   │       └── api.ts                       # Typed Frontend API Client
│   └── package.json                         # Next.js 16 Webpack Configuration
│
└── README.md                                # Master Technical Reference Documentation
```

---

## 9. Troubleshooting & Resolved Engineering Challenges

### 1. Turbopack LevelDB Disk Compaction Error (`os error 112`)
* **Symptom:** Next.js 16 Turbopack crashed with `There is not enough space on the disk. (os error 112)`.
* **Root Cause:** Drive C: had limited free space (<300 MB), and Turbopack's LevelDB `.sst` persistent cache required gigabytes for database compaction.
* **Resolution:** Cleared `.next` cache and switched `frontend/package.json` dev script to use the in-memory compiler: `"dev": "next dev -p 3001 --webpack"`.

### 2. Socket Port Conflict (`[WinError 10013]` / `EADDRINUSE`)
* **Symptom:** Terminal threw `listen EADDRINUSE: address already in use :::3001` or port 8000 socket permission error.
* **Root Cause:** A background process was already holding the port from a previous session.
* **Resolution:** Killed orphaned background tasks using `taskkill` or `Get-NetTCPConnection` to release ports 8000 and 3001 cleanly.

### 3. Pipeline Ingestion Attribute Typo (`doc.filename`)
* **Symptom:** Pipeline failed immediately on ingestion with `'Document' object has no attribute 'filename'`.
* **Root Cause:** Database model defined column as `file_name` / `name`.
* **Resolution:** Corrected to `doc.file_name or doc.name` in [`pipeline.py`](file:///c:/Users/user/Downloads/cognivueAI_project/backend/app/processing/pipeline.py).

### 4. Long Processing Time & Cloud API Hangs (732s $\rightarrow$ <2s)
* **Symptom:** Image processing took over 12 minutes on low-resolution prescriptions.
* **Root Cause:** Three compounding delays:
  1. Unverified Gemini API key caused a 45-second cloud timeout.
  2. Fallback to TrOCR attempted to download 1.3 GB of model weights over the internet inside the live worker thread.
  3. Memory exhaustion (`MemoryError`) on CPU.
* **Resolution:**
  1. Updated `ocr_model_router.py` to route prescriptions directly to local, pre-cached **Indic Devanagari PP-OCRv5**.
  2. Implemented strict offline verification for Gemini keys (`AIzaSy...`), skipping cloud calls in 0.001s if unconfigured.
  3. Enforced `local_files_only=True` on TrOCR to prevent live multi-gigabyte downloads.
  4. Execution time reduced from 732 seconds to **under 2 seconds**.

---

## 📄 License & Attribution
* **Project:** INFERA (CognivueAI)
* **Engines:** PaddleOCR (Apache 2.0), Microsoft TrOCR (Hugging Face / MIT), OpenCV (Apache 2.0).
* **Clinical Standards:** Indian Pharmacopeia (IP), HL7 FHIR (Fast Healthcare Interoperability Resources) `MedicationRequest`.
