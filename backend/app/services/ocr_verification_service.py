import re
import difflib
import uuid
import logging
from typing import List, Dict, Any, Optional, Tuple, Set
from enum import Enum
from pydantic import BaseModel, Field

from app.schemas.ocr_schemas import StandardizedOCRResponse, OCRRegion

logger = logging.getLogger(__name__)


class ConfidenceLevel(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    UNREADABLE = "unreadable"
    HUMAN_VERIFICATION_REQUIRED = "human_verification_required"


class TextAgreementStatus(str, Enum):
    CONSENSUS = "consensus"            # Multiple models produce identical or near-identical readings
    CONFLICTING = "conflicting"        # Models produce divergent readings
    SINGLE_MODEL = "single_model"      # Captured by only one model
    MISSING = "missing"                # Omitted by one or more engines
    UNREADABLE = "unreadable"          # Deemed unrecognizable or heavily degraded


class ConfidenceType(str, Enum):
    CALIBRATED = "calibrated"                   # Derived from native model probabilities/logits
    HEURISTIC_ESTIMATE = "heuristic_estimate"   # Derived from multi-model agreement & image quality signals


class ComparisonSegment(BaseModel):
    segment_id: str
    page_number: int = 1
    primary_reading: str
    model_readings: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Individual model transcriptions: {model_name: extracted_text}"
    )
    agreement_status: TextAgreementStatus
    confidence_level: ConfidenceLevel
    confidence_type: ConfidenceType = ConfidenceType.HEURISTIC_ESTIMATE
    calibrated_confidence: Optional[float] = None
    uncertainty_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Estimated uncertainty (0.0 = completely certain, 1.0 = completely uncertain)"
    )
    uncertain_characters: List[str] = Field(default_factory=list)
    alternative_readings: List[str] = Field(default_factory=list)
    bbox: Optional[Dict[str, float]] = None
    requires_human_verification: bool = False
    verification_reason: Optional[str] = None


class ModelComparisonReport(BaseModel):
    report_id: str
    document_id: Optional[str] = None
    document_type: str
    models_compared: List[str]
    total_segments: int
    consensus_count: int
    conflict_count: int
    unreadable_count: int
    human_verification_required_count: int
    matching_text: List[str] = Field(default_factory=list)
    conflicting_segments: List[ComparisonSegment] = Field(default_factory=list)
    missing_text: List[Dict[str, Any]] = Field(default_factory=list)
    segments: List[ComparisonSegment] = Field(default_factory=list)
    consensus_transcript: str
    safety_disclaimer: str = (
        "NOTE: Model consensus does NOT guarantee factual or medical correctness. "
        "Any critical findings, medication dosages, or legal terms must be verified "
        "by a certified human professional before action or dispensing."
    )

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


class OCRVerificationService:
    """
    Multi-Model OCR Comparison and Verification Engine for INFERA.
    
    Cross-evaluates transcriptions across:
    1. Google Gemini Vision
    2. PaddleOCR PP-OCRv5
    3. Microsoft TrOCR (microsoft/trocr-base-handwritten)
    4. PaddleOCR PP-StructureV3
    
    Identifies:
    - High-agreement matching text (consensus)
    - Conflicting text (divergent transcriptions)
    - Missing text (captured by one engine, omitted by another)
    - Character-level uncertainties and ambiguous glyphs
    - Unreadable regions requiring human verification
    
    CALIBRATION POLICY:
    - Uses true calibrated float confidence scores from models that support them.
    - Uses explicitly labeled heuristic uncertainty estimates for uncalibrated models.
    - Strict warning: Model agreement does not guarantee factual correctness.
    """

    def __init__(self):
        pass

    def verify_and_compare(
        self,
        model_responses: Dict[str, StandardizedOCRResponse],
        document_id: Optional[str] = None,
        document_type: str = "general_document",
        image_quality_score: Optional[float] = None
    ) -> ModelComparisonReport:
        """
        Executes multi-model alignment, discrepancy detection, and uncertainty categorization.
        """
        active_models = list(model_responses.keys())
        if not active_models:
            return self._build_empty_report(document_id, document_type)

        # 1. Collect and segment texts from all engines
        raw_texts: Dict[str, str] = {
            m: resp.extracted_text for m, resp in model_responses.items() if resp and resp.extracted_text
        }

        # Select primary model baseline (prefer Gemini Vision or PaddleOCR if available)
        primary_key = (
            "gemini_vision" if "gemini_vision" in raw_texts else
            ("paddleocr_pp_ocr_v5" if "paddleocr_pp_ocr_v5" in raw_texts else active_models[0])
        )

        primary_resp = model_responses.get(primary_key)
        primary_text = raw_texts.get(primary_key, "")

        # 2. Extract line/clause segments from primary response or combine
        line_segments = self._split_into_logical_segments(primary_text, primary_resp)

        comparison_segments: List[ComparisonSegment] = []
        matching_text_list: List[str] = []
        conflicting_segments_list: List[ComparisonSegment] = []
        missing_text_list: List[Dict[str, Any]] = []

        consensus_lines: List[str] = []

        for idx, seg in enumerate(line_segments):
            seg_text = seg["text"]
            p_num = seg.get("page_number", 1)
            bbox = seg.get("bbox")

            # Collect readings from all available models for this segment
            model_readings: Dict[str, Optional[str]] = {}
            for m_name, resp in model_responses.items():
                m_reading = self._find_best_segment_reading(seg_text, resp.extracted_text)
                model_readings[m_name] = m_reading

            # Evaluate agreement status and compute uncertainty
            agreement, conf_level, conf_type, calib_conf, uncertainty, uncertain_chars, alts, needs_human, reason = (
                self._evaluate_segment_uncertainty(
                    seg_text=seg_text,
                    readings=model_readings,
                    model_responses=model_responses,
                    document_type=document_type,
                    image_quality_score=image_quality_score
                )
            )

            comp_segment = ComparisonSegment(
                segment_id=f"seg_{idx + 1}",
                page_number=p_num,
                primary_reading=seg_text,
                model_readings=model_readings,
                agreement_status=agreement,
                confidence_level=conf_level,
                confidence_type=conf_type,
                calibrated_confidence=calib_conf,
                uncertainty_score=uncertainty,
                uncertain_characters=uncertain_chars,
                alternative_readings=alts,
                bbox=bbox,
                requires_human_verification=needs_human,
                verification_reason=reason
            )

            comparison_segments.append(comp_segment)

            if agreement == TextAgreementStatus.CONSENSUS:
                matching_text_list.append(seg_text)
                consensus_lines.append(seg_text)
            elif agreement == TextAgreementStatus.CONFLICTING:
                conflicting_segments_list.append(comp_segment)
                # In consensus transcript, clearly mark conflicting terms
                best_rep = f"{seg_text} [CONFLICT: {', '.join(alts[:2])}]" if alts else seg_text
                consensus_lines.append(best_rep)
            elif agreement == TextAgreementStatus.UNREADABLE:
                consensus_lines.append(f"[UNREADABLE REGION - Human Review Required: {seg_text[:30]}]")
            else:
                consensus_lines.append(seg_text)

        # 3. Detect text captured by other models but missing in primary
        for m_name, resp in model_responses.items():
            if m_name == primary_key:
                continue
            for line in resp.extracted_text.split("\n"):
                s_line = line.strip()
                if len(s_line) > 10 and not any(self._text_similarity(s_line, cs.primary_reading) > 0.6 for cs in comparison_segments):
                    missing_text_list.append({
                        "captured_by": m_name,
                        "omitted_by": primary_key,
                        "text": s_line
                    })

        # Summary Metrics
        consensus_cnt = sum(1 for s in comparison_segments if s.agreement_status == TextAgreementStatus.CONSENSUS)
        conflict_cnt = sum(1 for s in comparison_segments if s.agreement_status == TextAgreementStatus.CONFLICTING)
        unreadable_cnt = sum(1 for s in comparison_segments if s.agreement_status == TextAgreementStatus.UNREADABLE)
        human_req_cnt = sum(1 for s in comparison_segments if s.requires_human_verification)

        return ModelComparisonReport(
            report_id=f"rep_{uuid.uuid4().hex[:8]}",
            document_id=document_id,
            document_type=document_type,
            models_compared=active_models,
            total_segments=len(comparison_segments),
            consensus_count=consensus_cnt,
            conflict_count=conflict_cnt,
            unreadable_count=unreadable_cnt,
            human_verification_required_count=human_req_cnt,
            matching_text=matching_text_list,
            conflicting_segments=conflicting_segments_list,
            missing_text=missing_text_list,
            segments=comparison_segments,
            consensus_transcript="\n".join(consensus_lines)
        )

    # ---------------- Uncertainty Calibration & Evaluation ----------------

    def _evaluate_segment_uncertainty(
        self,
        seg_text: str,
        readings: Dict[str, Optional[str]],
        model_responses: Dict[str, StandardizedOCRResponse],
        document_type: str,
        image_quality_score: Optional[float]
    ) -> Tuple[TextAgreementStatus, ConfidenceLevel, ConfidenceType, Optional[float], float, List[str], List[str], bool, Optional[str]]:
        """
        Determines the agreement status, confidence calibration, uncertainty score,
        alternative readings, and whether human verification is mandated.
        """
        valid_readings = [v.strip() for v in readings.values() if v and v.strip()]
        if not valid_readings:
            return (
                TextAgreementStatus.UNREADABLE,
                ConfidenceLevel.UNREADABLE,
                ConfidenceType.HEURISTIC_ESTIMATE,
                None,
                1.0,
                [],
                [],
                True,
                "No readable transcription from any model"
            )

        # Check native model confidence
        native_confidences = []
        for m_name, resp in model_responses.items():
            if resp.confidence is not None:
                native_confidences.append(resp.confidence)
            # Check regional confidence if available
            for r in resp.regions:
                if r.confidence is not None and self._text_similarity(r.text, seg_text) > 0.6:
                    native_confidences.append(r.confidence)

        has_calibrated = len(native_confidences) > 0
        conf_type = ConfidenceType.CALIBRATED if has_calibrated else ConfidenceType.HEURISTIC_ESTIMATE
        calibrated_val = round(sum(native_confidences) / len(native_confidences), 4) if has_calibrated else None

        # Compare pair-wise similarities across models
        unique_readings = list(dict.fromkeys(valid_readings))
        sims = []
        for i in range(len(unique_readings)):
            for j in range(i + 1, len(unique_readings)):
                sims.append(self._text_similarity(unique_readings[i], unique_readings[j]))

        avg_similarity = sum(sims) / len(sims) if sims else 1.0

        # Character discrepancies
        uncertain_chars = self._find_character_discrepancies(unique_readings)

        # Alternative readings
        alternatives = [r for r in unique_readings if r.lower() != seg_text.lower()]

        # Identify unreadable signs (e.g. repeated symbols, illegible tokens)
        is_garbled = bool(re.search(r"[\?\^~]{2,}|[^\w\s.,;:/\-–%]{3,}", seg_text))
        is_critical_field = self._is_critical_clinical_or_financial(seg_text, document_type)

        # Calculate uncertainty score (0.0 to 1.0)
        base_uncertainty = 1.0 - avg_similarity
        if calibrated_val is not None:
            # Blend 50% calibrated model error and 50% inter-model divergence
            uncertainty = round(0.5 * (1.0 - calibrated_val) + 0.5 * base_uncertainty, 3)
        else:
            # Heuristic estimate based on divergence and image quality
            quality_factor = (1.0 - (image_quality_score or 0.8)) * 0.3
            uncertainty = round(min(1.0, base_uncertainty + quality_factor), 3)

        if is_garbled:
            uncertainty = max(uncertainty, 0.85)

        # Assign Agreement Status
        if len(unique_readings) == 1:
            agreement = TextAgreementStatus.CONSENSUS if len(valid_readings) > 1 else TextAgreementStatus.SINGLE_MODEL
        elif len(alternatives) > 0 and (is_critical_field or avg_similarity < 0.99):
            agreement = TextAgreementStatus.CONFLICTING
        elif avg_similarity >= 0.88:
            agreement = TextAgreementStatus.CONSENSUS
        elif avg_similarity < 0.4 or is_garbled:
            agreement = TextAgreementStatus.UNREADABLE
        else:
            agreement = TextAgreementStatus.CONFLICTING

        # Assign Confidence Level & Human Verification Flag
        needs_human = False
        reason = None

        if is_garbled or agreement == TextAgreementStatus.UNREADABLE:
            conf_level = ConfidenceLevel.UNREADABLE
            needs_human = True
            reason = "Illegible or garbled characters detected across OCR models"
        elif agreement == TextAgreementStatus.CONFLICTING:
            conf_level = ConfidenceLevel.LOW
            needs_human = True
            reason = f"Models diverged on transcription: {', '.join(alternatives[:3])}"
        elif uncertainty > 0.35:
            conf_level = ConfidenceLevel.LOW
            needs_human = True
            reason = f"High uncertainty score ({uncertainty})"
        elif uncertainty > 0.15:
            conf_level = ConfidenceLevel.MEDIUM
            if is_critical_field:
                needs_human = True
                reason = "Critical medical or financial field requires verification"
        else:
            conf_level = ConfidenceLevel.HIGH

        # Force human verification on critical medical dosages if any doubt exists
        if is_critical_field and (len(alternatives) > 0 or uncertainty > 0.1):
            needs_human = True
            conf_level = ConfidenceLevel.HUMAN_VERIFICATION_REQUIRED
            reason = "Clinical safety mandate: critical dosage or medicine transcription discrepancy"

        return (
            agreement,
            conf_level,
            conf_type,
            calibrated_val,
            uncertainty,
            uncertain_chars,
            alternatives,
            needs_human,
            reason
        )

    # ---------------- Helper Algorithms ----------------

    def _split_into_logical_segments(
        self,
        text: str,
        resp: Optional[StandardizedOCRResponse]
    ) -> List[Dict[str, Any]]:
        """Splits full text into lines or bounding-box anchored segments."""
        if resp and resp.regions:
            # Use regions directly if available
            segments = []
            for idx, r in enumerate(resp.regions):
                if r.text.strip():
                    bbox_dict = None
                    if isinstance(r.bounding_box, list):
                        if len(r.bounding_box) == 4 and all(isinstance(v, (int, float)) for v in r.bounding_box):
                            bbox_dict = {"x": r.bounding_box[0], "y": r.bounding_box[1], "width": r.bounding_box[2], "height": r.bounding_box[3]}
                        elif hasattr(r, 'x') and hasattr(r, 'y'):
                            bbox_dict = {"x": getattr(r, 'x'), "y": getattr(r, 'y'), "width": getattr(r, 'width'), "height": getattr(r, 'height')}
                    segments.append({
                        "text": r.text.strip(),
                        "page_number": getattr(r, "page_number", 1),
                        "bbox": bbox_dict
                    })
            if segments:
                return segments

        # Fallback to line split
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        return [{"text": l, "page_number": 1, "bbox": None} for l in lines]

    def _find_best_segment_reading(self, target_segment: str, full_model_text: str) -> Optional[str]:
        """Locates the closest corresponding line or phrase in a model's transcription."""
        if not full_model_text:
            return None

        target_lower = target_segment.lower().strip()
        lines = [l.strip() for l in full_model_text.split("\n") if l.strip()]

        # 1. Exact match
        for l in lines:
            if l.lower() == target_lower:
                return l

        # 2. Substring match
        for l in lines:
            if target_lower in l.lower() or l.lower() in target_lower:
                return l

        # 3. Fuzzy similarity match
        best_line = None
        best_sim = 0.0
        for l in lines:
            sim = self._text_similarity(target_lower, l.lower())
            if sim > best_sim and sim > 0.4:
                best_sim = sim
                best_line = l

        return best_line

    def _text_similarity(self, a: str, b: str) -> float:
        """Returns normalized SequenceMatcher similarity ratio (0.0 to 1.0)."""
        return difflib.SequenceMatcher(None, a.strip().lower(), b.strip().lower()).ratio()

    def _find_character_discrepancies(self, readings: List[str]) -> List[str]:
        """Identifies character-level ambiguities e.g. '0' vs 'O', '1' vs 'l', '5' vs 'S'."""
        if len(readings) < 2:
            return []

        discrepancies: Set[str] = set()
        matcher = difflib.SequenceMatcher(None, readings[0], readings[1])
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag in ("replace", "delete", "insert"):
                sub_a = readings[0][i1:i2]
                sub_b = readings[1][j1:j2]
                if sub_a or sub_b:
                    discrepancies.add(f"'{sub_a}' ↔ '{sub_b}'")

        return list(discrepancies)[:5]

    def _is_critical_clinical_or_financial(self, text: str, document_type: str) -> bool:
        """Flags terms involving dosages, medications, monetary totals, or patient IDs."""
        text_lower = text.lower()
        if "prescription" in document_type.lower() or "medical" in document_type.lower():
            # Medication dosages e.g. 500mg, 10ml, twice daily, BID, TID
            if re.search(r"\b\d+\s*(mg|ml|mcg|g|tablets?|capsules?)\b", text_lower):
                return True
            if any(term in text_lower for term in ("rx", "take", "daily", "bid", "tid", "qid", "sos", "prn", "bedtime", "dosage", "diagnosis")):
                return True

        # Financial values
        if re.search(r"(\$|₹|€|£)\s*\d+|\b\d+\.\d{2}\b|total|balance|due", text_lower):
            return True

        return False

    def _build_empty_report(self, document_id: Optional[str], document_type: str) -> ModelComparisonReport:
        return ModelComparisonReport(
            report_id=f"rep_{uuid.uuid4().hex[:8]}",
            document_id=document_id,
            document_type=document_type,
            models_compared=[],
            total_segments=0,
            consensus_count=0,
            conflict_count=0,
            unreadable_count=0,
            human_verification_required_count=0,
            matching_text=[],
            conflicting_segments=[],
            missing_text=[],
            segments=[],
            consensus_transcript="[No OCR outputs provided for comparison]"
        )
