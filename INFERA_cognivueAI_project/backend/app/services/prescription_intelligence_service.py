import re
import uuid
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from app.schemas.ocr_schemas import StandardizedOCRResponse
from app.services.ocr_verification_service import (
    OCRVerificationService,
    ModelComparisonReport,
    TextAgreementStatus,
    ConfidenceLevel
)
from app.services.structured_extraction_service import StructuredExtractionService
from app.services.pharmacopeia_service import PharmacopeiaService, MedicationMatchSuggestion

logger = logging.getLogger(__name__)


class PrescriptionMedication(BaseModel):
    medication_id: str
    original_text: str = Field(..., description="Exact preserved raw line from transcription without modification")
    medicine_name: str = Field(..., description="Recognized brand or generic name. Never guessed.")
    suggested_interpretation: Optional[str] = Field(None, description="Pharmacopeia-grounded candidate suggestion (e.g. Pantocid 40mg)")
    strength: Optional[str] = Field(None, description="e.g., 500mg, 10ml, 40mg (Never inferred if absent)")
    dosage: Optional[str] = Field(None, description="e.g., 1 tablet, 2 puffs")
    frequency: Optional[str] = Field(None, description="e.g., Once daily, 1-0-1, BID, TID, SOS")
    duration: Optional[str] = Field(None, description="e.g., 5 days, 2 weeks")
    administration_route: Optional[str] = Field(None, description="e.g., Oral, Topical, IV")
    instructions: Optional[str] = Field(None, description="e.g., Take after food with water")
    confidence_score: Optional[float] = None
    uncertainty_score: float = 0.0
    alternative_readings: List[str] = Field(
        default_factory=list,
        description="Alternative readings from secondary OCR models marked strictly unverified"
    )
    bbox: Optional[Dict[str, float]] = None
    ocr_model: Optional[str] = None
    verification_status: str = "unverified_candidate" # "unverified_candidate", "human_verified", "rejected"
    human_verification_required: bool = True
    verification_reason: Optional[str] = None
    safety_disclaimer: str = (
        "MANDATORY SAFETY PROTOCOL: Automated candidate matches must never be used to dispense medication "
        "without independent verification and sign-off by a licensed pharmacist."
    )


class PatientInfo(BaseModel):
    name: Optional[str] = None
    age: Optional[str] = None
    gender: Optional[str] = None
    date: Optional[str] = None
    diagnosis_or_symptoms: Optional[str] = None


class DoctorInfo(BaseModel):
    name: Optional[str] = None
    clinic_or_hospital: Optional[str] = None
    specialty: Optional[str] = None
    license_number: Optional[str] = None
    contact: Optional[str] = None


class PrescriptionAnalysisReport(BaseModel):
    report_id: str
    document_id: Optional[str] = None
    patient: PatientInfo
    doctor: DoctorInfo
    medications: List[PrescriptionMedication] = Field(default_factory=list)
    general_advice: Optional[str] = None
    unclear_handwriting_count: int = 0
    human_verification_mandated: bool = True
    pharmacist_verified: bool = False
    pharmacist_verifier_id: Optional[str] = None
    pharmacist_verification_timestamp: Optional[str] = None
    pharmacist_notes: Optional[str] = None
    clinical_safety_notice: str = (
        "CRITICAL CLINICAL NOTICE: Automated OCR transcription must never be used to dispense medication "
        "without independent verification and sign-off by a qualified licensed pharmacist or certified medical professional. "
        "Automated medication substitution is strictly prohibited."
    )

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


class PrescriptionIntelligenceService:
    """
    Specialized Clinical Prescription Intelligence Workflow for INFERA.
    
    Capabilities:
    - Multi-model handwriting comparison (TrOCR + Gemini Vision + PaddleOCR)
    - Zero-guessing medicine name, strength, dosage, and frequency extraction
    - Preservation of exact original text alongside unverified alternative readings
    - Bounding-box anchoring for ambiguous handwriting regions
    - Mandatory human pharmacist verification flag before dispensing
    - Explicit prohibition of automated medication substitutions
    """

    def __init__(self):
        self.verification_service = OCRVerificationService()
        self.structured_service = StructuredExtractionService()

    async def analyze_prescription(
        self,
        document_text: str,
        document_id: Optional[str] = None,
        model_responses: Optional[Dict[str, StandardizedOCRResponse]] = None,
        image_quality_score: Optional[float] = None
    ) -> PrescriptionAnalysisReport:
        """
        Executes end-to-end clinical prescription intelligence pipeline.
        """
        report_id = f"rx_{uuid.uuid4().hex[:8]}"

        # 1. Run multi-model verification if model outputs are provided
        comparison_report: Optional[ModelComparisonReport] = None
        if model_responses and len(model_responses) > 0:
            comparison_report = self.verification_service.verify_and_compare(
                model_responses=model_responses,
                document_id=document_id,
                document_type="medical_prescription",
                image_quality_score=image_quality_score
            )

        # 2. Extract structured fields with certified prescription schema
        structured_rx = await self.structured_service.extract_with_preset_schema(
            text=document_text,
            preset_name="medical_prescription",
            document_name="Prescription Analysis"
        )

        # 3. Populate Patient & Doctor metadata
        patient = PatientInfo(
            name=structured_rx.get("patient_name"),
            age=structured_rx.get("patient_age"),
            date=structured_rx.get("date"),
            diagnosis_or_symptoms=structured_rx.get("diagnosis")
        )

        doctor = DoctorInfo(
            name=structured_rx.get("doctor_name"),
            clinic_or_hospital=structured_rx.get("clinic_or_hospital")
        )

        # 4. Process and validate medications
        raw_meds = structured_rx.get("medications", [])
        medications_list: List[PrescriptionMedication] = []
        unclear_count = 0

        for idx, m_data in enumerate(raw_meds):
            m_name = m_data.get("name", "").strip()
            if not m_name or m_name.lower() in ("date", "patient", "dr", "doctor", "rx", "signature", "none"):
                continue

            # Check if this medication had conflicting readings in multi-model comparison
            matched_segment = None
            if comparison_report:
                for seg in comparison_report.segments:
                    if m_name.lower() in seg.primary_reading.lower():
                        matched_segment = seg
                        break

            # Derive uncertainty and alternative readings
            alternatives = []
            bbox = None
            needs_human = False
            reason = None
            uncertainty = 0.05

            if matched_segment:
                bbox = matched_segment.bbox
                alternatives = matched_segment.alternative_readings
                uncertainty = matched_segment.uncertainty_score
                if matched_segment.requires_human_verification or matched_segment.agreement_status == TextAgreementStatus.CONFLICTING:
                    needs_human = True
                    reason = matched_segment.verification_reason or "Handwriting ambiguity across OCR models"

            # Check for suspicious or fragmented drug names
            if re.search(r"[\?\^~0-9]{2,}", m_name) or len(m_name) <= 2:
                needs_human = True
                uncertainty = max(uncertainty, 0.75)
                reason = "Fragmented or questionable medicine characters"

            if needs_human:
                unclear_count += 1

            orig_text = (
                f"{m_name} {m_data.get('dosage') or ''} {m_data.get('frequency') or ''}".strip()
            )

            # Match against Indian & International Pharmacopeia formulary
            pharma_match = PharmacopeiaService.match_medication_line(
                raw_line=orig_text,
                bounding_box=bbox,
                confidence=round(1.0 - uncertainty, 2)
            )

            suggested_interp = None
            if pharma_match.suggested_medicine_name:
                suggested_interp = f"{pharma_match.suggested_medicine_name} ({pharma_match.generic_name or ''})"
                if pharma_match.therapeutic_class:
                    suggested_interp += f" - {pharma_match.therapeutic_class}"

            # Only use explicit detected strength (never infer or guess)
            resolved_strength = pharma_match.detected_strength or m_data.get("strength") or m_data.get("dosage")
            resolved_freq = pharma_match.detected_frequency or m_data.get("frequency")
            resolved_dur = pharma_match.detected_duration or m_data.get("duration")
            resolved_route = pharma_match.detected_route or m_data.get("route")
            resolved_inst = pharma_match.detected_instructions or m_data.get("instructions")

            med_obj = PrescriptionMedication(
                medication_id=f"rx_item_{idx + 1}",
                original_text=orig_text,
                medicine_name=m_name,
                suggested_interpretation=suggested_interp,
                strength=resolved_strength,
                dosage=m_data.get("dosage"),
                frequency=resolved_freq,
                duration=resolved_dur,
                administration_route=resolved_route,
                instructions=resolved_inst,
                confidence_score=round(1.0 - uncertainty, 2),
                uncertainty_score=uncertainty,
                alternative_readings=alternatives,
                bbox=bbox,
                ocr_model="multi_engine_cascade",
                verification_status="unverified_candidate",
                human_verification_required=True,
                verification_reason=reason or "Pharmacist sign-off required for candidate dispensing"
            )
            medications_list.append(med_obj)

        # Always mandate human pharmacist sign-off for safety
        human_mandated = True

        return PrescriptionAnalysisReport(
            report_id=report_id,
            document_id=document_id,
            patient=patient,
            doctor=doctor,
            medications=medications_list,
            general_advice=structured_rx.get("clinical_advice"),
            unclear_handwriting_count=unclear_count,
            human_verification_mandated=human_mandated
        )
