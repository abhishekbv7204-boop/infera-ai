import time
import logging
from typing import Union, Optional, Dict, Any, List
import numpy as np

from app.schemas.ocr_schemas import (
    StandardizedOCRResponse,
    OCRRegion,
    OCRRegionType
)
from app.services.model_manager import ocr_model_manager

logger = logging.getLogger(__name__)

class OCRModelRouter:
    """
    Intelligent Multi-Engine OCR Router for INFERA.
    
    Dynamically routes documents to the optimal OCR engine based on
    document classification and quality analysis:
    - Handwritten Prescriptions: Gemini Vision + TrOCR
    - Handwritten Notes: TrOCR + Gemini Vision
    - Printed Documents: PaddleOCR + Gemini Vision
    - Tables: PP-StructureV3 + PaddleOCR
    - Medical Reports: PaddleOCR + Gemini Vision
    - Complex Documents: PP-StructureV3 + Gemini Vision
    """

    ROUTING_TABLE = {
        "medical_prescription": {
            "primary": "paddleocr_pp_ocr_v5",
            "secondary": "microsoft_trocr",
            "tertiary": "indic_ocr_devanagari_v5",
            "combine": False
        },
        "handwritten_notes": {
            "primary": "microsoft_trocr",
            "secondary": "gemini_vision",
            "tertiary": "ollama_vision",
            "combine": True
        },
        "indic_document": {
            "primary": "indic_ocr_devanagari_v5",
            "secondary": "gemini_vision",
            "tertiary": "paddleocr_pp_ocr_v5",
            "combine": True
        },
        "printed_document": {
            "primary": "paddleocr_pp_ocr_v5",
            "secondary": "indic_ocr_devanagari_v5",
            "tertiary": "gemini_vision",
            "combine": False
        },
        "table_document": {
            "primary": "paddleocr_pp_structure_v3",
            "secondary": "paddleocr_pp_ocr_v5",
            "tertiary": "gemini_vision",
            "combine": True
        },
        "table": {
            "primary": "paddleocr_pp_structure_v3",
            "secondary": "paddleocr_pp_ocr_v5",
            "tertiary": "gemini_vision",
            "combine": True
        },
        "medical_report": {
            "primary": "paddleocr_pp_ocr_v5",
            "secondary": "gemini_vision",
            "tertiary": "indic_ocr_devanagari_v5",
            "combine": True
        },
        "invoice": {
            "primary": "paddleocr_pp_ocr_v5",
            "secondary": "gemini_vision",
            "tertiary": "paddleocr_pp_structure_v3",
            "combine": False
        },
        "receipt": {
            "primary": "paddleocr_pp_ocr_v5",
            "secondary": "gemini_vision",
            "tertiary": "indic_ocr_devanagari_v5",
            "combine": False
        },
        "complex_document": {
            "primary": "paddleocr_pp_structure_v3",
            "secondary": "gemini_vision",
            "tertiary": "indic_ocr_devanagari_v5",
            "combine": True
        },
        "general_text_image": {
            "primary": "paddleocr_pp_ocr_v5",
            "secondary": "microsoft_trocr",
            "tertiary": "indic_ocr_devanagari_v5",
            "combine": False
        }
    }

    def __init__(self, manager=None):
        self.manager = manager or ocr_model_manager

    def select_engine_pair(self, document_type: str) -> Dict[str, Any]:
        """Looks up primary, secondary, and combine policy for document type."""
        normalized = document_type.lower().strip()
        return self.ROUTING_TABLE.get(normalized, self.ROUTING_TABLE["general_text_image"])

    async def route_and_execute(
        self,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str = "general_text_image",
        forced_engine: Optional[str] = None,
        enable_multi_engine: bool = True
    ) -> StandardizedOCRResponse:
        """
        Executes primary engine with automatic fallback and optional multi-engine fusion.
        """
        start_time = time.time()
        routing = self.select_engine_pair(document_type)

        primary_key = forced_engine or routing["primary"]
        secondary_key = routing.get("secondary") if primary_key != routing.get("secondary") else None
        tertiary_key = routing.get("tertiary") or "gemini_vision"
        should_combine = routing.get("combine", False) and enable_multi_engine and not forced_engine

        # If Google Gemini Vision API key is configured and AI_PROVIDER is not explicitly ollama, promote fast-path for all image categories
        try:
            import os as _os
            ai_prov = _os.environ.get("AI_PROVIDER", "gemini").strip().lower()
            gemini_svc = self.manager.get_service("gemini_vision")
            if not forced_engine and ai_prov != "ollama" and gemini_svc and gemini_svc.is_available():
                tertiary_key = secondary_key
                secondary_key = primary_key
                primary_key = "gemini_vision"
                logger.info(f"Google AI Studio (Gemini Vision) active — elevated to primary fast-path engine for '{document_type}'.")
        except Exception:
            pass

        logger.info(f"Routing document type '{document_type}' -> Primary: {primary_key}, Secondary: {secondary_key}, Tertiary: {tertiary_key}, Combine: {should_combine}")

        # Helper to check if response has genuine valid extracted text
        def is_valid_success(resp: Optional[StandardizedOCRResponse]) -> bool:
            if resp is None or resp.status not in ("success", "degraded"):
                return False
            text = (resp.extracted_text or "").strip()
            if not text:
                return False
            if text.startswith("[") and text.endswith("]"):
                return False
            return True

        # 1. Execute Primary Engine
        primary_response = await self._execute_single_engine(primary_key, image_input, document_type)

        # If primary succeeded with valid text and multi-engine fusion is not needed, return immediately
        if is_valid_success(primary_response) and not should_combine:
            return primary_response

        # 2. If primary failed or produced no valid text, cascade to secondary engine
        secondary_response = None
        if (not is_valid_success(primary_response)) and secondary_key:
            logger.warning(f"Primary engine '{primary_key}' returned non-valid output. Cascading to secondary '{secondary_key}'...")
            secondary_response = await self._execute_single_engine(secondary_key, image_input, document_type)
            if is_valid_success(secondary_response):
                secondary_response.metadata = {
                    "primary_engine_attempted": primary_key,
                    "primary_error": primary_response.error_message,
                    "fallback_activated": True
                }
                return secondary_response

        # 3. If both primary and secondary failed/degraded, attempt tertiary engine (e.g. TrOCR or Ollama)
        if (not is_valid_success(primary_response)) and (not is_valid_success(secondary_response)) and tertiary_key:
            logger.warning(f"Both primary and secondary engines degraded. Cascading to tertiary '{tertiary_key}'...")
            tertiary_response = await self._execute_single_engine(tertiary_key, image_input, document_type)
            if is_valid_success(tertiary_response):
                tertiary_response.metadata = {
                    "cascade_chain": [primary_key, secondary_key, tertiary_key],
                    "tertiary_fallback_activated": True
                }
                return tertiary_response

        # 4. If multi-engine fusion is required and both engines can contribute (e.g. Prescriptions & Tables)
        if should_combine and secondary_key and is_valid_success(primary_response):
            try:
                sec_resp = secondary_response or await self._execute_single_engine(secondary_key, image_input, document_type)
                if is_valid_success(sec_resp):
                    return self._fuse_responses(primary_response, sec_resp, document_type, start_time)
            except Exception as e:
                logger.error(f"Multi-engine fusion secondary run error: {e}")

        # Return best available response (or secondary if primary totally failed)
        if secondary_response is not None and is_valid_success(secondary_response):
            return secondary_response
        return primary_response

    async def _execute_single_engine(
        self,
        engine_key: str,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str
    ) -> StandardizedOCRResponse:
        """Invokes a specific OCR service safely within error isolation boundaries."""
        try:
            service = self.manager.get_service(engine_key)

            if hasattr(service, "is_available") and not service.is_available():
                logger.info(f"Skipping unconfigured/unavailable OCR engine '{engine_key}' immediately.")
                return StandardizedOCRResponse(
                    model_name=engine_key,
                    document_type=document_type,
                    extracted_text="",
                    regions=[],
                    confidence=None,
                    processing_time=0.001,
                    status="failed",
                    error_message=f"Engine '{engine_key}' is offline or not configured."
                )

            if engine_key == "gemini_vision":
                return await service.analyze_document(image_input, document_type=document_type)
            elif engine_key == "paddleocr_pp_ocr_v5":
                return await service.recognize(image_input, document_type=document_type)
            elif engine_key == "indic_ocr_devanagari_v5":
                return await service.recognize_indic(image_input, document_type=document_type)
            elif engine_key == "microsoft_trocr":
                return await service.recognize_handwriting(image_input, document_type=document_type)
            elif engine_key == "paddleocr_pp_structure_v3":
                return await service.analyze_structure(image_input, document_type=document_type)
            elif engine_key == "ollama_vision":
                return await service.recognize_vision(image_input, document_type=document_type)
            else:
                raise ValueError(f"Unknown OCR engine key: {engine_key}")

        except Exception as e:
            logger.error(f"Error executing engine '{engine_key}': {e}", exc_info=True)
            return StandardizedOCRResponse(
                model_name=engine_key,
                document_type=document_type,
                extracted_text="",
                regions=[],
                confidence=None,
                processing_time=0.0,
                status="failed",
                error_message=str(e)
            )

    def _fuse_responses(
        self,
        resp_a: StandardizedOCRResponse,
        resp_b: StandardizedOCRResponse,
        document_type: str,
        start_time: float
    ) -> StandardizedOCRResponse:
        """Fuses regions, structured data, and transcriptions from two engines."""
        combined_regions: List[OCRRegion] = []
        seen_texts = set()

        for reg in resp_a.regions:
            t = reg.text.strip().lower()
            if t and t not in seen_texts:
                seen_texts.add(t)
                combined_regions.append(reg)

        for reg in resp_b.regions:
            t = reg.text.strip().lower()
            if t and t not in seen_texts:
                seen_texts.add(t)
                combined_regions.append(reg)

        # Merge extracted text
        text_a = resp_a.extracted_text.strip()
        text_b = resp_b.extracted_text.strip()
        if text_a and text_b:
            fused_text = f"{text_a}\n\n--- Supplemental Line Transcription ---\n{text_b}"
        else:
            fused_text = text_a or text_b

        # Merge structured entities
        fused_struct: Dict[str, Any] = {}
        if resp_a.structured_data:
            fused_struct.update(resp_a.structured_data)
        if resp_b.structured_data:
            for k, v in resp_b.structured_data.items():
                if k not in fused_struct:
                    fused_struct[k] = v

        elapsed = round(time.time() - start_time, 3)
        confs = [r.confidence for r in combined_regions if r.confidence is not None]
        avg_conf = round(float(sum(confs) / len(confs)), 3) if confs else resp_a.confidence

        return StandardizedOCRResponse(
            model_name=f"ensemble({resp_a.model_name} + {resp_b.model_name})",
            document_type=document_type,
            extracted_text=fused_text,
            regions=combined_regions,
            confidence=avg_conf,
            processing_time=elapsed,
            status="success",
            structured_data=fused_struct if fused_struct else None
        )

# Global singleton
ocr_model_router = OCRModelRouter()
