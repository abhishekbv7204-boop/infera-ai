import time
import json
import asyncio
import logging
from typing import Dict, List, Any, Optional, AsyncGenerator
from datetime import datetime

logger = logging.getLogger(__name__)

CANONICAL_STAGES = [
    {"id": "01_ingestion", "name": "Document Ingestion", "step": 1},
    {"id": "02_quality", "name": "Image Quality Assessment", "step": 2},
    {"id": "03_preprocessing", "name": "Adaptive Image Preprocessing", "step": 3},
    {"id": "04_classification", "name": "Document Classification", "step": 4},
    {"id": "05_language", "name": "Language & Script Detection", "step": 5},
    {"id": "06_model_selection", "name": "OCR Model Selection", "step": 6},
    {"id": "07_paddleocr", "name": "PaddleOCR PP-OCRv5 Execution", "step": 7},
    {"id": "08_trocr", "name": "TrOCR Handwritten Execution", "step": 8},
    {"id": "09_indic_ocr", "name": "Indic OCR Execution", "step": 9},
    {"id": "10_gemini_vision", "name": "Gemini Vision Execution", "step": 10},
    {"id": "11_text_extraction", "name": "Text & Spatial Extraction", "step": 11},
    {"id": "12_entity_extraction", "name": "Entity & Pharmacopeia Extraction", "step": 12},
    {"id": "13_ai_interpretation", "name": "Multi-Model Cross-Verification", "step": 13},
    {"id": "14_verification", "name": "Clinical Pharmacist Audit Check", "step": 14},
    {"id": "15_final_result", "name": "Final Knowledge Graph & Vectorization", "step": 15}
]

class PipelineTelemetryTracker:
    """
    Central Event Bus for the INFERA Live Intelligence Trace.
    Tracks real backend execution events and provides Server-Sent Events (SSE) streaming.
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(PipelineTelemetryTracker, cls).__new__(cls)
            cls._instance._init_tracker()
        return cls._instance

    def _init_tracker(self):
        # Maps doc_id -> list of completed/in-progress stage telemetry dicts
        self._doc_traces: Dict[str, Dict[str, Dict[str, Any]]] = {}
        # Maps doc_id -> list of active subscriber asyncio.Queue
        self._subscribers: Dict[str, List[asyncio.Queue]] = {}

    def init_document_trace(self, document_id: str):
        """Initializes empty trace state for all 15 stages."""
        self._doc_traces[document_id] = {}
        for st in CANONICAL_STAGES:
            self._doc_traces[document_id][st["id"]] = {
                "stage_id": st["id"],
                "stage_name": st["name"],
                "step_number": st["step"],
                "status": "pending", # pending, in_progress, completed, failed, skipped
                "start_time": None,
                "completion_time": None,
                "duration_seconds": None,
                "model_name": None,
                "info": "Queued for execution",
                "warnings": [],
                "errors": [],
                "fallback_decision": None
            }

    def record_stage_event(
        self,
        document_id: str,
        stage_id: str,
        status: str, # in_progress, completed, failed, skipped
        model_name: Optional[str] = None,
        info: Optional[str] = None,
        warning: Optional[str] = None,
        error: Optional[str] = None,
        duration_s: Optional[float] = None,
        fallback_decision: Optional[str] = None
    ):
        """Records an actual execution event and broadcasts immediately to SSE subscribers."""
        if document_id not in self._doc_traces:
            self.init_document_trace(document_id)

        doc_trace = self._doc_traces[document_id]
        if stage_id not in doc_trace:
            return

        stage_data = doc_trace[stage_id]
        stage_data["status"] = status
        now_str = datetime.utcnow().strftime("%H:%M:%S.%f")[:-3]

        if status == "in_progress" and not stage_data["start_time"]:
            stage_data["start_time"] = now_str
        elif status in ("completed", "failed", "skipped"):
            stage_data["completion_time"] = now_str
            if duration_s is not None:
                stage_data["duration_seconds"] = round(duration_s, 3)

        if model_name:
            stage_data["model_name"] = model_name
        if info:
            stage_data["info"] = info
        if warning:
            stage_data["warnings"].append(warning)
        if error:
            stage_data["errors"].append(error)
        if fallback_decision:
            stage_data["fallback_decision"] = fallback_decision

        # Broadcast event to all SSE queues connected for this doc
        event_payload = {
            "document_id": document_id,
            "stage": stage_data,
            "timestamp": now_str
        }

        if document_id in self._subscribers:
            dead_queues = []
            for q in self._subscribers[document_id]:
                try:
                    q.put_nowait(event_payload)
                except Exception:
                    dead_queues.append(q)
            for dq in dead_queues:
                self._subscribers[document_id].remove(dq)

    def get_document_trace(self, document_id: str) -> List[Dict[str, Any]]:
        """Returns ordered list of all 15 stages and their metrics."""
        if document_id not in self._doc_traces:
            self.init_document_trace(document_id)
        doc_trace = self._doc_traces[document_id]
        return [doc_trace[st["id"]] for st in CANONICAL_STAGES if st["id"] in doc_trace]

    async def subscribe_sse(self, document_id: str) -> AsyncGenerator[str, None]:
        """Server-Sent Events generator yielding events as they happen."""
        q = asyncio.Queue()
        if document_id not in self._subscribers:
            self._subscribers[document_id] = []
        self._subscribers[document_id].append(q)

        # 1. Yield snapshot of current state first
        current_trace = self.get_document_trace(document_id)
        init_packet = json.dumps({"type": "INIT_SNAPSHOT", "stages": current_trace})
        yield f"data: {init_packet}\n\n"

        # 2. Stream live updates
        try:
            while True:
                try:
                    event = await asyncio.wait_for(q.get(), timeout=30.0)
                    packet = json.dumps({"type": "STAGE_UPDATE", "data": event})
                    yield f"data: {packet}\n\n"

                    # Check if final stage is completed or failed
                    st = event.get("stage", {})
                    if st.get("stage_id") == "15_final_result" and st.get("status") in ("completed", "failed"):
                        final_packet = json.dumps({"type": "TRACE_COMPLETED", "document_id": document_id})
                        yield f"data: {final_packet}\n\n"
                        break
                except asyncio.TimeoutError:
                    # Keep-alive heartbeat comment
                    yield ": ping\n\n"
        finally:
            if document_id in self._subscribers and q in self._subscribers[document_id]:
                self._subscribers[document_id].remove(q)

# Global singleton
pipeline_telemetry = PipelineTelemetryTracker()
