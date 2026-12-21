import os
import base64
import time
import json
import logging
from typing import Union, Optional, Dict, Any, List
import urllib.request
import urllib.error
import numpy as np

from app.schemas.ocr_schemas import (
    StandardizedOCRResponse,
    OCRRegion,
    OCRRegionType,
    ModelInitializationStatus
)
from app.processing.image_preprocessor import AdvancedOpenCVEngine

logger = logging.getLogger(__name__)

class OllamaVisionService:
    """
    Local Vision-Language Model OCR Service for INFERA via Ollama.
    
    Compatible Models:
    - llama3.2-vision
    - llava:7b / llava:13b
    - minicpm-v
    - bakllava
    
    Provides 100% offline, privacy-preserving multimodal document understanding
    and doctor prescription interpretation.
    """

    DEFAULT_VISION_MODELS = [
        "llama3.2-vision",
        "llama3.2-vision:latest",
        "llava",
        "llava:latest",
        "minicpm-v"
    ]

    def __init__(
        self,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None
    ):
        self.base_url = (base_url or os.environ.get("OLLAMA_BASE_URL") or "http://127.0.0.1:11434").rstrip("/")
        self.model_name = model_name or os.environ.get("OLLAMA_VISION_MODEL")
        self.timeout = float(os.environ.get("OLLAMA_TIMEOUT_SECONDS", "60.0"))
        self._cached_available_model: Optional[str] = None
        self._last_health_check: float = 0.0

    def is_available(self) -> bool:
        """Checks if Ollama daemon is reachable and has a vision model available."""
        now = time.time()
        if self._cached_available_model and (now - self._last_health_check) < 30.0:
            return True

        try:
            req = urllib.request.Request(f"{self.base_url}/api/tags", method="GET")
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                if resp.status == 200:
                    data = json.loads(resp.read().decode())
                    installed = [m.get("name", "").lower() for m in data.get("models", [])]
                    
                    # If specific model requested
                    if self.model_name:
                        for m in installed:
                            if self.model_name.lower() in m:
                                self._cached_available_model = m
                                self._last_health_check = now
                                return True

                    # Find any compatible vision model
                    for vm in self.DEFAULT_VISION_MODELS:
                        for inst in installed:
                            if vm in inst:
                                self._cached_available_model = inst
                                self._last_health_check = now
                                return True
        except Exception:
            pass

        self._cached_available_model = None
        self._last_health_check = now
        return False

    def get_status(self) -> ModelInitializationStatus:
        if self.is_available():
            return ModelInitializationStatus.READY
        return ModelInitializationStatus.UNLOADED

    async def recognize_vision(
        self,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str = "general_text_image",
        page_number: int = 1
    ) -> StandardizedOCRResponse:
        """
        Sends image and clinical prompt to local Ollama vision model.
        """
        start_time = time.time()
        if not self.is_available():
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name=f"ollama/{self.model_name or 'vision'}",
                document_type=document_type,
                extracted_text="[Ollama Vision unavailable: local daemon not running or vision model not pulled]",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="degraded",
                error_message="Ollama vision model not accessible on localhost"
            )

        active_model = self._cached_available_model or self.model_name or "llama3.2-vision"

        # Prepare base64 image bytes
        if isinstance(image_input, np.ndarray):
            raw_bytes = AdvancedOpenCVEngine.to_bytes(image_input, ext=".png")
        elif isinstance(image_input, str):
            with open(image_input, "rb") as f:
                raw_bytes = f.read()
        elif isinstance(image_input, bytes):
            raw_bytes = image_input
        else:
            raw_bytes = b""

        b64_image = base64.b64encode(raw_bytes).decode("utf-8")

        prompt = (
            "You are an expert document OCR and medical prescription analyst. "
            "Examine this document image with utmost precision:\n"
            "1. Transcribe all legible text verbatim, preserving line breaks and reading order.\n"
            "2. If this is a doctor prescription, identify the patient name, date, and list each medication with dosage and frequency.\n"
            "3. If any region is illegible or ambiguous cursive shorthand, mark it explicitly as [Unclear Handwriting].\n"
            "4. Do not guess or invent unwritten words. Output only the accurate transcription."
        )

        payload = {
            "model": active_model,
            "prompt": prompt,
            "images": [b64_image],
            "stream": False
        }

        try:
            req_data = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                f"{self.base_url}/api/generate",
                data=req_data,
                headers={"Content-Type": "application/json"},
                method="POST"
            )

            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status == 200:
                    resp_json = json.loads(resp.read().decode("utf-8"))
                    generated_text = resp_json.get("response", "").strip()
                    elapsed = round(time.time() - start_time, 3)

                    lines = [line.strip() for line in generated_text.split("\n") if line.strip()]
                    regions = [
                        OCRRegion(
                            text=l,
                            region_type=OCRRegionType.TEXT,
                            confidence=0.88,
                            page_number=page_number
                        )
                        for l in lines
                    ]

                    return StandardizedOCRResponse(
                        model_name=f"ollama/{active_model}",
                        document_type=document_type,
                        extracted_text=generated_text,
                        regions=regions,
                        confidence=0.88,
                        processing_time=elapsed,
                        status="success" if generated_text else "degraded",
                        metadata={"local_execution": True, "provider": "ollama"}
                    )
                else:
                    elapsed = round(time.time() - start_time, 3)
                    return StandardizedOCRResponse(
                        model_name=f"ollama/{active_model}",
                        document_type=document_type,
                        extracted_text="",
                        regions=[],
                        confidence=None,
                        processing_time=elapsed,
                        status="failed",
                        error_message=f"Ollama returned HTTP status {resp.status}"
                    )
        except Exception as e:
            elapsed = round(time.time() - start_time, 3)
            logger.warning(f"Ollama vision execution failed: {e}")
            return StandardizedOCRResponse(
                model_name=f"ollama/{active_model}",
                document_type=document_type,
                extracted_text="",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="failed",
                error_message=str(e)
            )
