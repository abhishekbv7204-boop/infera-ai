# INFERA – Live Intelligence Trace Architecture & Specification Report

**Document ID:** `INF-TRC-2026-003`  
**System:** INFERA Cognitive Pipeline Observability Engine (`app.services.telemetry_service`)  
**Transport:** HTTP/1.1 Server-Sent Events (SSE) + ReSTful Snapshot Polling  
**Status:** Certified Engineering Report  

---

## 1. Executive Summary

Traditional AI applications present users with opaque loading spinners while complex vision and transformer models execute in the background. If a model hangs, degrades, or falls back to an alternate engine, the user is left uninformed.

The **INFERA LIVE INTELLIGENCE TRACE** introduces a deterministic, real-time observability bus that tracks and broadcasts **15 canonical execution stages** of the cognitive processing pipeline. Every stage records true start and completion timestamps, millisecond-accurate durations, the exact deep learning model invoked, warnings, and fallback cascades. Users and administrators can inspect the live stream in real time or audit completed document traces post-execution.

---

## 2. Telemetry Architecture

```
                 [Document Processing Pipeline]
                               │
               ┌───────────────┴───────────────┐
               ▼                               ▼
      [Pipeline Execution]           [PipelineTelemetryTracker]
      • Stage Start Event             • In-Memory Ring Buffer
      • Model Invocation              • Async Event Queue
      • Fallback Cascade              • Duration Calculator
      • Stage Complete Event          • JSON Serializer
               │                               │
               └───────────────┬───────────────┘
                               │
                               ▼
                   ┌───────────────────────┐
                   │  FastAPI Event Stream │
                   │  (Server-Sent Events) │
                   └───────────┬───────────┘
                               │
                               ▼
                   ┌───────────────────────┐
                   │   Next.js Frontend    │
                   │  • Screen 4 Stepper   │
                   │  • Workspace Trace Tab│
                   │  • Telemetry Modal    │
                   └───────────────────────┘
```

---

## 3. The 15 Canonical Execution Stages

The pipeline follows a standardized sequence of 15 canonical stages:

| Stage # | Stage Key | Canonical Stage Name | Engine / Technology | Typical Latency |
|:---:|:---|:---|:---|:---:|
| **1** | `01_ingestion` | Document Ingestion & Validation | FastAPI / Binary Buffer | $10 - 25$ ms |
| **2** | `02_quality` | Image Quality & Contrast Pre-Flight | OpenCV Laplacian / Variance | $50 - 90$ ms |
| **3** | `03_preprocessing` | Adaptive OpenCV Enhancement | CLAHE + Bilateral Filter | $80 - 150$ ms |
| **4** | `04_classification` | Document Classification | CV Structural Heuristics | $30 - 60$ ms |
| **5** | `05_language` | Language & Script Detection | Unicode Range Analysis | $15 - 30$ ms |
| **6** | `06_model_selection` | OCR Model Router & Cascade Policy | Dynamic Routing Matrix | $5 - 10$ ms |
| **7** | `07_paddleocr` | PaddleOCR PP-OCRv5 Execution | PaddlePaddle 3.11 Runtime | $150 - 250$ ms |
| **8** | `08_trocr` | Microsoft TrOCR Cursive Execution | PyTorch HuggingFace ViT | $200 - 400$ ms |
| **9** | `09_indic_ocr` | Indic Devanagari PP-OCRv5 Execution | Devanagari Mobile Rec v5 | $120 - 220$ ms |
| **10** | `10_gemini_vision` | Gemini Vision 2.5 Execution | Google GenAI API Client | $400 - 900$ ms |
| **11** | `11_text_extraction` | Text & Spatial Bounding Box Fusion | IoU Non-Max Suppression | $40 - 80$ ms |
| **12** | `12_entity_extraction` | Entity & Pharmacopeia Extraction | IP Formulary Fuzzy Engine | $30 - 60$ ms |
| **13** | `13_ai_interpretation` | Multi-Model Discrepancy Matrix | Consensus Scorer | $25 - 50$ ms |
| **14** | `14_verification` | Clinical Pharmacist Audit Check | Audit Workflow Router | $10 - 20$ ms |
| **15** | `15_final_result` | Knowledge Graph & Dense Vectorization | ChromaDB / Sentence-Tx | $100 - 200$ ms |

---

## 4. API Specification & Data Schemas

### 4.1 Server-Sent Events Endpoint
- **URL:** `GET /api/v1/ocr/trace/{document_id}/stream`
- **Headers:** `Accept: text/event-stream`
- **Behavior:** Streams incremental stage events in real time. Sends an initial full snapshot upon client connection, followed by live updates as each stage transitions.

### 4.2 ReST Snapshot Endpoint
- **URL:** `GET /api/v1/ocr/trace/{document_id}`
- **Headers:** `Accept: application/json`
- **Response Format:**
```json
{
  "trace_title": "INFERA LIVE INTELLIGENCE TRACE",
  "document_id": "doc_92837482",
  "stages_count": 15,
  "stages": [
    {
      "stage_id": "01_ingestion",
      "stage_name": "Document Ingestion",
      "step_number": 1,
      "status": "completed",
      "start_time": "2026-11-28T19:35:50.120Z",
      "completion_time": "2026-11-28T19:35:50.132Z",
      "duration_seconds": 0.012,
      "model_name": "FastAPI / OpenCV",
      "info": "Payload received (25 KB)",
      "warnings": [],
      "errors": [],
      "fallback_decision": null
    },
    {
      "stage_id": "09_indic_ocr",
      "stage_name": "Indic OCR Execution",
      "step_number": 9,
      "status": "completed",
      "start_time": "2026-11-28T19:35:51.200Z",
      "completion_time": "2026-11-28T19:35:51.342Z",
      "duration_seconds": 0.142,
      "model_name": "devanagari_PP-OCRv5_mobile_rec",
      "info": "Extracted Hindi text line: यह पर्ची 7 दिनों के लिए वैध रहेगी।",
      "warnings": [],
      "errors": [],
      "fallback_decision": "Primary Gemini timed out -> Cascaded to Indic OCR"
    }
  ]
}
```

---

## 5. Fallback Decision Tracking

When an OCR engine encounters an error, low confidence ($<0.70$), or network timeout, the router triggers an automatic cascade. The `PipelineTelemetryTracker` explicitly records the fallback reason:
- `primary_engine_attempted`: e.g., `gemini_vision`
- `cascade_reason`: e.g., `Timeout / Quota exceeded`
- `fallback_engine_invoked`: e.g., `indic_ocr_devanagari_v5`
- `fallback_outcome`: `Successful text recovery (Conf: 96%)`

This ensures that administrative users and auditors can determine exactly which engine generated every individual line of text.

---

## 6. Frontend Visual Integration

The Live Intelligence Trace is visualized across three locations in the INFERA user interface:
1. **Screen 4 (Intelligent Processing):** A 15-stage animated vertical stepper showing live laser scan animations, real-time status pills (`Queued`, `In Progress`, `Done`), and a terminal log console.
2. **Workspace Diagnostics Tab:** A detailed execution table displaying true milliseconds elapsed, engine models, and a raw JSON trace download button.
3. **Pipeline Diagnostics Modal:** Accessible from the top right of the workspace for on-demand performance auditing.
