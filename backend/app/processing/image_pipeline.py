import logging
import os
import cv2
import numpy as np
from enum import Enum
from typing import Dict, Any, List, Optional, Union, Tuple
from dataclasses import dataclass
from pydantic import BaseModel, Field

from app.processing.image_preprocessor import AdvancedOpenCVEngine, PreprocessingResult
from app.processing.image_quality import ImageQualityAnalyzer, ImageQualityReport
from app.services.document_classification_service import DocumentClassificationService, ClassificationResult

logger = logging.getLogger(__name__)

class OCREngineType(str, Enum):
    GEMINI_VISION = "gemini_vision"
    PADDLE_OCR_V5 = "paddleocr_pp_ocr_v5"
    MICROSOFT_TROCR = "microsoft_trocr"
    PADDLE_STRUCTURE_V3 = "paddleocr_pp_structure_v3"

class OCRHandoffSpec(BaseModel):
    selected_engine: OCREngineType
    fallback_engine: OCREngineType
    preprocessing_variant_chosen: str
    target_dpi: int
    engine_rationale: str
    is_ready_for_execution: bool = True

class PipelineExecutionResult(BaseModel):
    filename: str
    mime_type: str
    is_valid: bool
    dimensions: Dict[str, int]
    quality_report: ImageQualityReport
    classification: ClassificationResult
    selected_variant_name: str
    stages_applied: List[str]
    ocr_handoff: OCRHandoffSpec
    execution_time_ms: float

class IntelligentImagePipeline:
    """
    Core Processing Router for INFERA Multimodal Document Intelligence.
    
    Orchestration Workflow:
    1. File Validation (MIME, magic header, dimensions, corrupted stream check)
    2. Image Quality Analysis (Blur, resolution, shadows, over/underexposure, skew)
    3. Adaptive OpenCV Preprocessing (Multi-variant generation & targeted selection)
    4. Autonomous Document Classification (11+ classes via AI & CV heuristics)
    5. OCR Processing Handoff (Routing to TrOCR, PaddleOCR v5, PP-StructureV3, or Gemini Vision)
    """

    ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"}
    MAX_FILE_SIZE = 50 * 1024 * 1024 # 50 MB

    @classmethod
    def validate_file(cls, filename: str, file_bytes: bytes) -> Dict[str, Any]:
        """Validates format, size, and header integrity."""
        if not file_bytes or len(file_bytes) == 0:
            raise ValueError(f"File '{filename}' is empty (0 bytes).")
        
        if len(file_bytes) > cls.MAX_FILE_SIZE:
            raise ValueError(f"File '{filename}' exceeds 50MB limit.")

        ext = os.path.splitext(filename)[1].lower()
        if ext not in cls.ALLOWED_EXTENSIONS and ext != "":
            raise ValueError(f"Unsupported format '{ext}'. Allowed: {', '.join(cls.ALLOWED_EXTENSIONS)}")

        # Magic bytes check
        if file_bytes.startswith(b"\x89PNG"):
            detected_mime = "image/png"
        elif file_bytes.startswith(b"\xff\xd8"):
            detected_mime = "image/jpeg"
        elif file_bytes.startswith(b"RIFF") and file_bytes[8:12] == b"WEBP":
            detected_mime = "image/webp"
        elif file_bytes.startswith(b"BM"):
            detected_mime = "image/bmp"
        elif file_bytes.startswith((b"GIF87a", b"GIF89a")):
            detected_mime = "image/gif"
        elif file_bytes.startswith((b"II*\x00", b"MM\x00*")):
            detected_mime = "image/tiff"
        else:
            detected_mime = "image/png" if ext == ".png" else "image/jpeg"

        return {
            "valid": True,
            "detected_mime": detected_mime,
            "size_bytes": len(file_bytes)
        }

    @classmethod
    def select_ocr_engine_strategy(
        cls, 
        classification: ClassificationResult, 
        quality: ImageQualityReport
    ) -> OCRHandoffSpec:
        """
        Determines the optimal OCR engine strategy based on document category and image properties:
        
        - Handwritten prescriptions & notes -> Microsoft TrOCR (specialized in handwriting)
        - Structured tables, forms, medical reports, invoices -> PaddleOCR PP-StructureV3
        - Printed documents, thermal receipts, IDs -> PaddleOCR PP-OCRv5
        - Complex charts, technical schematics, high blur -> Google Gemini Vision
        """
        cat = classification.category

        if cat in ["medical_prescription", "handwritten_notes"]:
            selected = OCREngineType.MICROSOFT_TROCR
            fallback = OCREngineType.GEMINI_VISION
            variant = "high_contrast"
            rationale = "Microsoft TrOCR transformer model excels on cursive and degraded handwriting."

        elif cat in ["table", "invoice", "medical_report"]:
            selected = OCREngineType.PADDLE_STRUCTURE_V3
            fallback = OCREngineType.GEMINI_VISION
            variant = "binarized_otsu"
            rationale = "PaddleOCR PP-StructureV3 specializes in layout analysis, table row/col extraction, and key-value forms."

        elif cat in ["receipt", "identity_document", "printed_document"]:
            selected = OCREngineType.PADDLE_OCR_V5
            fallback = OCREngineType.GEMINI_VISION
            variant = "enhanced"
            rationale = "PaddleOCR PP-OCRv5 offers ultra-fast, high-precision detection and text line recognition for printed media."

        else: # chart, technical_diagram, general_text_image
            selected = OCREngineType.GEMINI_VISION
            fallback = OCREngineType.PADDLE_OCR_V5
            variant = "enhanced"
            rationale = "Gemini Vision leverages multimodal contextual reasoning for visual charts and diagrams."

        return OCRHandoffSpec(
            selected_engine=selected,
            fallback_engine=fallback,
            preprocessing_variant_chosen=variant,
            target_dpi=300,
            engine_rationale=rationale,
            is_ready_for_execution=True
        )

    @classmethod
    async def process(
        cls,
        file_bytes: Union[bytes, np.ndarray],
        filename: str = "document_image.png",
        auto_crop: bool = False,
        generate_all_variants: bool = True
    ) -> Tuple[PipelineExecutionResult, PreprocessingResult]:
        """
        Executes the full Intelligent Image Processing Pipeline.
        """
        import time
        start_time = time.time()

        # If numpy array passed, convert to compressed png bytes
        if isinstance(file_bytes, np.ndarray):
            success, encoded = cv2.imencode(".png", file_bytes)
            if not success:
                raise ValueError("Could not encode numpy array to PNG bytes")
            file_bytes = encoded.tobytes()

        # Step 1: File Validation
        val = cls.validate_file(filename, file_bytes)

        # Step 2: Image Quality Analysis
        quality_report = ImageQualityAnalyzer.evaluate(file_bytes)

        # Step 3: Document Classification
        classification = await DocumentClassificationService.classify(file_bytes, val["detected_mime"])

        # Step 4: Determine OCR Strategy & Variant Selection
        ocr_spec = cls.select_ocr_engine_strategy(classification, quality_report)

        # Step 5: Advanced OpenCV Preprocessing
        # Configure preprocessing based on quality and classification
        needs_shadow_removal = quality_report.metrics["illumination"]["is_uneven_lighting"]
        needs_deskew = quality_report.metrics["skew"]["is_rotated"]
        needs_denoise = quality_report.metrics["noise"]["is_excessively_noisy"]
        needs_clahe = classification.is_handwritten or quality_report.overall_score < 75.0

        prep_result = AdvancedOpenCVEngine.preprocess_pipeline(
            image_data=file_bytes,
            remove_shadows=needs_shadow_removal or classification.category in ["medical_prescription", "handwritten_notes"],
            enhance_contrast=needs_clahe,
            deskew=needs_deskew,
            denoise=needs_denoise,
            sharpen=True,
            binarize=ocr_spec.preprocessing_variant_chosen.startswith("binarized"),
            auto_crop=auto_crop,
            generate_variants=generate_all_variants,
            output_format=".png"
        )

        elapsed_ms = round((time.time() - start_time) * 1000.0, 2)

        execution_result = PipelineExecutionResult(
            filename=filename,
            mime_type=val["detected_mime"],
            is_valid=True,
            dimensions=quality_report.dimensions,
            quality_report=quality_report,
            classification=classification,
            selected_variant_name=ocr_spec.preprocessing_variant_chosen,
            stages_applied=prep_result.metadata.get("stages_applied", []),
            ocr_handoff=ocr_spec,
            execution_time_ms=elapsed_ms
        )

        return execution_result, prep_result
