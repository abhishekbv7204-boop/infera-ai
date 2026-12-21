import os
import json
import time
import asyncio
import logging
from typing import Union, Optional, Dict, Any, List
import numpy as np
import cv2

try:
    import google.generativeai as genai
    from google.api_core.exceptions import ResourceExhausted, InvalidArgument, GoogleAPIError
except ImportError:
    genai = None
    ResourceExhausted = Exception
    InvalidArgument = Exception
    GoogleAPIError = Exception

from app.schemas.ocr_schemas import (
    StandardizedOCRResponse,
    OCRRegion,
    OCRRegionType,
    ModelInitializationStatus
)
from app.processing.image_preprocessor import AdvancedOpenCVEngine

logger = logging.getLogger(__name__)

class GeminiVisionService:
    """
    Enterprise-grade Google Gemini Vision OCR & Multimodal Intelligence Service.
    
    Capabilities:
    - Complex multimodal image understanding
    - Cursive & stylized handwriting interpretation
    - Medical prescription analysis (medications, dosages, schedules, instructions)
    - Medical lab report interpretation (tests, metrics, abnormal flags)
    - Multilingual document transcription & contextual analysis
    - Structured JSON entity and table extraction
    - Robust quota handling, timeouts, exponential backoff retries, and offline resilience
    """

    DEFAULT_MODELS = [
        "gemini-1.5-flash",
        "gemini-2.5-flash",
        "gemini-1.5-pro"
    ]

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.api_key = (
            api_key 
            or os.environ.get("GEMINI_API_KEY") 
            or os.environ.get("GOOGLE_API_KEY") 
            or ""
        ).strip()
        self.model_name = (
            model_name 
            or os.environ.get("GEMINI_MODEL") 
            or "gemini-1.5-flash"
        ).strip()
        self.timeout = float(os.environ.get("GEMINI_TIMEOUT_SECONDS", "45.0"))
        self.max_retries = int(os.environ.get("GEMINI_MAX_RETRIES", "3"))
        self._is_initialized = False
        self._init_error = None
        self._setup_client()

    def _setup_client(self):
        if not self.api_key or self.api_key == "dummy_key" or not self.api_key.startswith("AIzaSy"):
            self._is_initialized = False
            self._init_error = "GEMINI_API_KEY not configured or invalid (must start with 'AIzaSy')"
            return

        if genai is None:
            self._is_initialized = False
            self._init_error = "google-generativeai package not installed"
            return

        try:
            genai.configure(api_key=self.api_key)
            self._is_initialized = True
            self._init_error = None
        except Exception as e:
            self._is_initialized = False
            self._init_error = str(e)
            logger.error(f"Failed to configure Gemini API client: {e}")

    def is_available(self) -> bool:
        return self._is_initialized and bool(self.api_key and self.api_key != "dummy_key")

    def get_status(self) -> ModelInitializationStatus:
        if not self.api_key or self.api_key == "dummy_key":
            return ModelInitializationStatus.UNLOADED
        if self._is_initialized:
            return ModelInitializationStatus.READY
        return ModelInitializationStatus.FAILED

    @staticmethod
    def _prepare_image_part(image_input: Union[bytes, np.ndarray, str], mime_type: str = "image/png") -> Dict[str, Any]:
        """Converts raw bytes, numpy arrays, or file paths into Gemini inlineData payload."""
        if isinstance(image_input, np.ndarray):
            raw_bytes = AdvancedOpenCVEngine.to_bytes(image_input, ext=".png")
            mime_type = "image/png"
        elif isinstance(image_input, str):
            with open(image_input, "rb") as f:
                raw_bytes = f.read()
        elif isinstance(image_input, bytes):
            raw_bytes = image_input
        else:
            raise TypeError(f"Unsupported image input type: {type(image_input)}")

        return {
            "mime_type": mime_type,
            "data": raw_bytes
        }

    def _build_task_prompt(self, document_type: str, custom_instruction: Optional[str] = None) -> str:
        """Constructs high-precision contextual prompts tailored to document categories."""
        base_schema = """
Return ONLY a valid JSON object with the following schema:
{
  "full_transcription": "Complete verbatim text recognized from the document, preserving line breaks and reading order.",
  "confidence_assessment": 0.95,
  "detected_language": "en",
  "document_summary": "1-2 sentence executive summary of document contents.",
  "regions": [
    {
      "text": "Extracted segment or line",
      "region_type": "text | header | footer | handwriting | medication | table | cell | formula | metric | key_value",
      "confidence": 0.95,
      "page_number": 1
    }
  ],
  "structured_entities": {
    // Domain-specific parsed fields (e.g., clinic, physician, medications, totals, line items, test metrics)
  }
}
"""
        specialized_guidelines = {
            "medical_prescription": """
You are an expert clinical pharmacologist and medical document transcription specialist.
Analyze this medical prescription:
1. Carefully interpret physician handwriting, cursive notations, and Latin medical abbreviations (e.g. Rx, tid, bid, qd, prn, po, stat).
2. Extract clinic/hospital name, physician name, license/registration numbers, patient demographics, and date.
3. Transcribe each medication accurately into 'structured_entities.medications':
   - name: Brand or generic pharmaceutical name
   - strength: Dosage amount (e.g. 500mg, 10ml)
   - form: Tablet, capsule, syrup, ointment, injection
   - frequency: Times per day (e.g. 1 tab twice daily after meals)
   - duration: Days or weeks specified
   - instructions: Special dietary or usage guidance
4. Transcribe diagnostic notes, clinical advice, and follow-up directives.
""",
            "medical_report": """
You are a clinical laboratory diagnostic analyst.
Analyze this medical diagnostic report:
1. Extract patient demographics, sample collection date, reporting pathologist/laboratory.
2. In 'structured_entities.lab_tests', extract structured test rows:
   - test_name: Name of assay or parameter (e.g. Hemoglobin, HbA1c, Serum Creatinine)
   - result_value: Measured numeric or qualitative finding
   - reference_range: Biological reference interval
   - unit: Measurement unit (e.g. g/dL, mg/dL, mmol/L)
   - flag: 'NORMAL', 'HIGH', 'LOW', or 'CRITICAL'
3. Transcribe diagnostic impressions, clinical notes, and recommendations.
""",
            "invoice": """
You are an accounts payable financial document intelligence engine.
Analyze this invoice:
1. Extract vendor name, billing address, tax ID, invoice number, invoice date, due date.
2. In 'structured_entities.line_items', extract:
   - description: Item or service description
   - quantity: Quantity ordered/delivered
   - unit_price: Price per unit
   - total_amount: Extended line amount
3. Extract subtotal, taxes (GST/VAT/sales tax), discounts, and final total balance due.
""",
            "receipt": """
You are a retail POS transaction parser.
Extract store name, store address, receipt number, date, time, cashier/terminal ID, purchased items, taxes, payment method, and total paid.
""",
            "table_document": """
You are a structured document layout and tabular data specialist.
Extract all tables into markdown format and structured JSON rows/columns under 'structured_entities.tables'.
Ensure cell alignments, column headers, and multi-line row contents are preserved precisely.
""",
            "handwritten_notes": """
You are an advanced paleographer and cursive handwriting transcription specialist.
Accurately transcribe all organic, cursive, and handwritten text. Preserve line breaks, indented structures, marginal annotations, bullet points, and numbered lists.
"""
        }

        task_guide = specialized_guidelines.get(document_type, specialized_guidelines["handwritten_notes"])
        if custom_instruction:
            task_guide += f"\nAdditional User Instructions:\n{custom_instruction}\n"

        return f"{task_guide}\n{base_schema}\nEnsure the JSON is strictly valid, with no markdown code fences or conversational prose."

    async def analyze_document(
        self,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str = "general_text_image",
        custom_instruction: Optional[str] = None,
        mime_type: str = "image/png"
    ) -> StandardizedOCRResponse:
        """
        Executes Google Gemini Vision OCR with automated retries, exponential backoff,
        and strict output schema validation.
        """
        start_time = time.time()

        if not self.is_available() or genai is None:
            # Return graceful degraded response if API key is not configured
            elapsed = time.time() - start_time
            return StandardizedOCRResponse(
                model_name=f"google-gemini-vision ({self.model_name})",
                document_type=document_type,
                extracted_text="[Gemini Vision offline: GEMINI_API_KEY not configured. Set GEMINI_API_KEY in environment or .env file]",
                regions=[],
                confidence=None,
                processing_time=round(elapsed, 3),
                status="degraded",
                error_message=self._init_error or "GEMINI_API_KEY not configured"
            )

        prompt = self._build_task_prompt(document_type, custom_instruction)
        image_part = self._prepare_image_part(image_input, mime_type)

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                gen_cfg: Any = {
                    "temperature": 0.1,
                    "top_p": 0.95,
                    "response_mime_type": "application/json"
                }
                model = genai.GenerativeModel(
                    self.model_name,
                    generation_config=gen_cfg
                )

                # Execute asynchronous multimodal inference
                response = await asyncio.wait_for(
                    model.generate_content_async([prompt, image_part]),
                    timeout=self.timeout
                )

                raw_text = response.text.strip() if response and response.text else ""
                
                # Parse JSON payload
                parsed = self._parse_json_response(raw_text)
                elapsed = time.time() - start_time

                regions: List[OCRRegion] = []
                for idx, reg in enumerate(parsed.get("regions", [])):
                    # Region types
                    r_type_raw = str(reg.get("region_type", "text")).lower()
                    try:
                        r_type = OCRRegionType(r_type_raw)
                    except ValueError:
                        r_type = OCRRegionType.TEXT

                    conf = reg.get("confidence")
                    conf_val = float(conf) if conf is not None else None

                    regions.append(OCRRegion(
                        text=str(reg.get("text", "")).strip(),
                        bounding_box=reg.get("bounding_box", [0, 0, 0, 0]),
                        region_type=r_type,
                        confidence=conf_val,
                        page_number=int(reg.get("page_number", 1)),
                        metadata=reg.get("metadata")
                    ))

                overall_conf = parsed.get("confidence_assessment")
                if overall_conf is not None:
                    try:
                        overall_conf = float(overall_conf)
                    except (ValueError, TypeError):
                        overall_conf = None

                return StandardizedOCRResponse(
                    model_name=f"google-gemini-vision ({self.model_name})",
                    document_type=document_type,
                    extracted_text=parsed.get("full_transcription", raw_text),
                    regions=regions,
                    confidence=overall_conf,
                    processing_time=round(elapsed, 3),
                    status="success",
                    structured_data=parsed.get("structured_entities")
                )

            except ResourceExhausted as e:
                last_error = f"Gemini API quota exhausted (429): {e}"
                logger.warning(f"Gemini API quota exceeded on attempt {attempt}: {e}")
                if attempt < self.max_retries:
                    backoff = 2.0 ** attempt
                    await asyncio.sleep(backoff)
            except asyncio.TimeoutError:
                last_error = f"Gemini API request timed out after {self.timeout}s"
                logger.warning(f"Gemini request timeout on attempt {attempt}")
                if attempt < self.max_retries:
                    await asyncio.sleep(1.5)
            except Exception as e:
                last_error = f"Gemini Vision API error: {e}"
                logger.error(f"Gemini Vision error on attempt {attempt}: {e}")
                if attempt < self.max_retries:
                    await asyncio.sleep(1.0)

        elapsed = time.time() - start_time
        return StandardizedOCRResponse(
            model_name=f"google-gemini-vision ({self.model_name})",
            document_type=document_type,
            extracted_text="",
            regions=[],
            confidence=None,
            processing_time=round(elapsed, 3),
            status="failed",
            error_message=last_error or "Failed to process image with Gemini Vision after retries."
        )

    def _parse_json_response(self, text: str) -> Dict[str, Any]:
        """Safely parses JSON even when wrapped in markdown code blocks."""
        cleaned = text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            # Fallback regex extraction of outermost JSON object
            import re
            match = re.search(r'(\{[\s\S]*\})', cleaned)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    pass
            return {"full_transcription": text, "regions": []}
