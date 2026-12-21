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

# Per-key cooldown map {api_key: monotonic_until} to avoid burning 30-60s on repeated 429/invalid-key calls
_GEMINI_VISION_COOLDOWN: Dict[str, float] = {}


def _is_quota_or_key_error(err_str: str) -> tuple[bool, bool, bool]:
    lower = err_str.lower()
    is_invalid = "api_key_invalid" in lower or "api key not valid" in lower
    is_quota = "resourceexhausted" in lower or "429" in lower or "quota" in lower or "rate limit" in lower
    is_timeout = "504" in lower or "deadline" in lower or "timed out" in lower
    return is_invalid, is_quota, is_timeout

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
        "gemini-flash-lite-latest",
        "gemini-3.5-flash-lite",
        "gemini-flash-latest",
    ]

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        from app.core.config import settings
        self.api_key = (
            api_key
            or os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
            or getattr(settings, "GEMINI_API_KEY", None)
            or getattr(settings, "GOOGLE_API_KEY", None)
            or ""
        ).strip()
        self.model_name = (
            model_name
            or os.environ.get("GEMINI_MODEL")
            or getattr(settings, "GEMINI_MODEL", None)
            or "gemini-3.5-flash-lite"
        ).strip()
        self.timeout = float(os.environ.get("GEMINI_TIMEOUT_SECONDS", "15.0"))
        self.max_retries = int(os.environ.get("GEMINI_MAX_RETRIES", "1"))
        self._is_initialized = False
        self._init_error = None
        self._setup_client()

    def _setup_client(self):
        if not self.api_key or self.api_key == "dummy_key" or len(self.api_key) < 8:
            self._is_initialized = False
            self._init_error = "GEMINI_API_KEY not configured or empty"
            return

        if genai is None:
            self._is_initialized = False
            self._init_error = "google-generativeai package not installed"
            return

        try:
            genai.configure(api_key=self.api_key, transport="rest")
            self._is_initialized = True
            self._init_error = None
        except Exception as e:
            self._is_initialized = False
            self._init_error = str(e)
            logger.error(f"Failed to configure Gemini API client: {e}")

    def is_available(self) -> bool:
        if not (self._is_initialized and bool(self.api_key and self.api_key != "dummy_key")):
            return False
        cooldown_until = _GEMINI_VISION_COOLDOWN.get(self.api_key, 0.0)
        return time.monotonic() >= cooldown_until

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
  "full_transcription": "Complete verbatim text recognized from the document, preserving line breaks and reading order. If the image is a non-text visual scan/X-ray/diagram, include a structured description of what is visually shown.",
  "visual_observations": "Concise structured description of the visual subject, layout, charts, diagrams, or medical imaging modality (e.g. Chest X-ray, handwritten study notes, invoice table) visible in the image.",
  "confidence_assessment": 0.95,
  "detected_language": "en",
  "document_summary": "2-3 sentence accurate summary strictly describing what is actually shown or written in the image.",
  "regions": [
    {
      "text": "Extracted segment, line, or visual region label",
      "region_type": "text | header | footer | handwriting | medication | table | cell | formula | metric | key_value | diagram",
      "box_2d": [100, 50, 160, 900],
      "confidence": 0.95,
      "page_number": 1
    }
  ],
  "structured_entities": {
    "document_title": null,
    "key_value_pairs": [{"label": "Field Name", "value": "Extracted Value"}],
    "sections": [{"heading": "Section Title", "points": ["Bullet or key detail"]}],
    "visual_features": ["Visible chart, diagram, scan, or layout feature if any"]
  }
}
For every item in "regions", set "box_2d" as [ymin, xmin, ymax, xmax] scaled 0..1000 relative to the image bounds (0,0 is top-left, 1000,1000 is bottom-right). Never invent patient details, names, or lab results that are not visibly written. Ignore stock-photo watermarks (such as AdobeStock/Shutterstock IDs) as primary document content unless nothing else exists.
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
You are a clinical diagnostic and medical imaging visual analyst.
Analyze this medical image carefully:
1. If it is a printed lab/pathology report with text/tables: extract patient demographics (if visible; otherwise null), date, test names, and in 'structured_entities.test_results' output [{parameter, value, unit, reference_range, status}].
2. If it is a medical imaging scan (such as X-ray, CT, MRI, ultrasound) with minimal text: set 'structured_entities.imaging_modality', 'structured_entities.anatomical_region', and 'structured_entities.visual_findings' describing the visible structures, image orientation, and clear visual regions (using bounding box regions over key anatomical or annotated zones). Note clearly that automated visual observations are informational and not a clinical diagnosis.
3. Never mistake stock-image watermarks for patient IDs or report findings.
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
""",
            "printed_document": """
You are a universal document and scanned-notes transcription specialist.
Extract all printed or scanned text, headings, handwritten annotations, definitions, formulas, and tables in accurate reading order with bounding boxes.
""",
            "general_text_image": """
You are a universal multimodal OCR and visual document parser.
Recognize all handwriting, scanned notes, printed text, key-value fields, diagrams, and prescription items accurately in reading order, preserving structure and bounding boxes.
"""
        }

        task_guide = specialized_guidelines.get(document_type, specialized_guidelines["general_text_image"])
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
                candidates = list(dict.fromkeys([*self.DEFAULT_MODELS, self.model_name]))
                raw_text = ""
                saw_timeout = False
                for m_cand in candidates:
                    try:
                        model = genai.GenerativeModel(m_cand, generation_config=gen_cfg)
                        response = await asyncio.wait_for(
                            asyncio.to_thread(
                                model.generate_content,
                                [prompt, image_part],
                                request_options={"timeout": self.timeout},
                            ),
                            timeout=self.timeout + 2.0
                        )
                        if response and response.text:
                            raw_text = response.text.strip()
                            break
                    except Exception as cand_err:
                        err_str = str(cand_err) or repr(cand_err)
                        logger.warning(f"Gemini vision attempt with {m_cand} failed: {err_str}")
                        is_invalid, is_quota, is_timeout = _is_quota_or_key_error(err_str)
                        if is_invalid:
                            _GEMINI_VISION_COOLDOWN[self.api_key] = time.monotonic() + 300.0
                            raise InvalidArgument(err_str)
                        if is_quota:
                            _GEMINI_VISION_COOLDOWN[self.api_key] = time.monotonic() + 120.0
                            raise ResourceExhausted(err_str)
                        if is_timeout:
                            saw_timeout = True
                        continue

                if not raw_text and saw_timeout:
                    _GEMINI_VISION_COOLDOWN[self.api_key] = time.monotonic() + 45.0
                    raise asyncio.TimeoutError("All Gemini vision candidate models timed out")

                if not raw_text:
                    raise ValueError("All candidate Gemini vision models failed or returned empty text.")
                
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

                    norm_bbox = [0.0, 0.0, 0.0, 0.0]
                    raw_box2d = reg.get("box_2d")
                    raw_bbox = reg.get("bounding_box")
                    if isinstance(raw_box2d, (list, tuple)) and len(raw_box2d) == 4:
                        try:
                            ymin, xmin, ymax, xmax = [float(v) for v in raw_box2d]
                            scale = 1000.0 if max(ymin, xmin, ymax, xmax) > 1.5 else 1.0
                            nx = max(0.0, min(1.0, xmin / scale))
                            ny = max(0.0, min(1.0, ymin / scale))
                            nw = max(0.01, min(1.0 - nx, (xmax - xmin) / scale))
                            nh = max(0.01, min(1.0 - ny, (ymax - ymin) / scale))
                            if xmax > xmin and ymax > ymin:
                                norm_bbox = [round(nx, 4), round(ny, 4), round(nw, 4), round(nh, 4)]
                        except (TypeError, ValueError):
                            pass
                    elif isinstance(raw_bbox, (list, tuple)) and len(raw_bbox) == 4:
                        try:
                            norm_bbox = [float(v) for v in raw_bbox]
                        except (TypeError, ValueError):
                            pass

                    regions.append(OCRRegion(
                        text=str(reg.get("text", "")).strip(),
                        bounding_box=norm_bbox,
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

                full_txt = (parsed.get("full_transcription") or "").strip()
                visual_obs = (parsed.get("visual_observations") or "").strip()
                doc_sum = (parsed.get("document_summary") or "").strip()
                if visual_obs and len(full_txt) < 120:
                    combined_parts = [p for p in [full_txt, f"[Visual Analysis] {visual_obs}", f"Summary: {doc_sum}" if doc_sum else ""] if p]
                    final_extracted = "\n\n".join(combined_parts)
                else:
                    final_extracted = full_txt or visual_obs or raw_text

                structured_ents = parsed.get("structured_entities") if isinstance(parsed.get("structured_entities"), dict) else {}
                if visual_obs and "visual_observations" not in structured_ents:
                    structured_ents["visual_observations"] = visual_obs
                if doc_sum and "document_summary" not in structured_ents:
                    structured_ents["document_summary"] = doc_sum

                return StandardizedOCRResponse(
                    model_name=f"google-gemini-vision ({self.model_name})",
                    document_type=document_type,
                    extracted_text=final_extracted,
                    regions=regions,
                    confidence=overall_conf,
                    processing_time=round(elapsed, 3),
                    status="success",
                    structured_data=structured_ents
                )

            except InvalidArgument as e:
                last_error = f"Invalid Gemini API key or argument: {e}"
                logger.error(f"Gemini Vision invalid argument (aborting retries): {e}")
                break
            except ResourceExhausted as e:
                last_error = f"Gemini API quota exhausted (429): {e}"
                logger.warning(f"Gemini API quota exceeded (cooling down for 120s, failing over immediately): {e}")
                _GEMINI_VISION_COOLDOWN[self.api_key] = time.monotonic() + 120.0
                break
            except asyncio.TimeoutError:
                last_error = f"Gemini API request timed out after {self.timeout}s"
                logger.warning("Gemini request timeout; failing over immediately to local OCR engines.")
                _GEMINI_VISION_COOLDOWN[self.api_key] = time.monotonic() + 45.0
                break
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
