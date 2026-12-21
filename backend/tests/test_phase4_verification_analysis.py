import os
import sys
import unittest
import asyncio
from unittest.mock import patch

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Ensure D drive cache
os.environ["TEMP"] = r"D:\infera_model_cache\temp"
os.environ["TMP"] = r"D:\infera_model_cache\temp"

from app.schemas.ocr_schemas import StandardizedOCRResponse, OCRRegion, OCRRegionType
from app.services.ocr_verification_service import (
    OCRVerificationService,
    ModelComparisonReport,
    ConfidenceLevel,
    TextAgreementStatus,
    ConfidenceType
)
from app.services.prescription_intelligence_service import (
    PrescriptionIntelligenceService,
    PrescriptionAnalysisReport
)
from app.services.universal_document_analysis_service import (
    UniversalDocumentAnalysisService,
    UniversalAnalysisReport
)
from app.main import app
from fastapi.testclient import TestClient
from app.core.database import SessionLocal
from app.models.domain import User, Document, DocumentPage, DocumentChunk, ChunkType
from app.core.security import create_access_token


class TestPhase4VerificationAndAnalysis(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Ensure demo user exists
        cls.user = cls.db.query(User).filter(User.email == "admin@infera.ai").first()
        if not cls.user:
            cls.user = User(
                email="admin@infera.ai",
                name="Admin Verifier",
                hashed_password="mock_password"
            )
            cls.db.add(cls.user)
            cls.db.commit()
            cls.db.refresh(cls.user)

        cls.token = create_access_token(data={"sub": cls.user.id})
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

        # Create dummy valid 100x100 PNG using cv2
        import cv2, numpy as np, tempfile
        cls.temp_img = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        cls.temp_img.close()
        dummy_mat = np.zeros((100, 100, 3), dtype=np.uint8)
        cv2.putText(dummy_mat, "Rx", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
        cv2.imwrite(cls.temp_img.name, dummy_mat)

        # Create test prescription document
        cls.test_doc = Document(
            user_id=cls.user.id,
            name="Rx_Sample_DrSmith.png",
            file_name="Rx_Sample_DrSmith.png",
            mime_type="image/png",
            file_size=1024,
            storage_path=cls.temp_img.name,
            document_type="medical_prescription"
        )
        cls.db.add(cls.test_doc)
        cls.db.commit()
        cls.db.refresh(cls.test_doc)

        cls.page = DocumentPage(
            document_id=cls.test_doc.id,
            page_number=1,
            text=(
                "Dr. John Evans, MD\n"
                "Metro Health Clinic\n"
                "Patient: Alice Walker, 34 Y / F\n"
                "Date: 2026-11-26\n"
                "Diagnosis: Hypertension & Diabetes\n"
                "Rx:\n"
                "1. Metformin 500mg - 1 tablet twice daily after meals\n"
                "2. Amlodipine 5mg - 1 tablet once daily in the morning"
            )
        )
        cls.db.add(cls.page)
        cls.db.commit()

        cls.chunk = DocumentChunk(
            document_id=cls.test_doc.id,
            page_id=cls.page.id,
            content=cls.page.text,
            chunk_type=ChunkType.TEXT,
            metadata_={"page_number": 1, "section": "Prescription"}
        )
        cls.db.add(cls.chunk)
        cls.db.commit()

    @classmethod
    def tearDownClass(cls):
        from app.models.domain import Entity, Fact, Relationship
        cls.db.query(Entity).filter(Entity.document_id == cls.test_doc.id).delete()
        cls.db.query(Fact).filter(Fact.document_id == cls.test_doc.id).delete()
        cls.db.query(Relationship).filter(Relationship.document_id == cls.test_doc.id).delete()
        cls.db.query(DocumentChunk).filter(DocumentChunk.document_id == cls.test_doc.id).delete()
        cls.db.query(DocumentPage).filter(DocumentPage.document_id == cls.test_doc.id).delete()
        cls.db.query(Document).filter(Document.id == cls.test_doc.id).delete()
        cls.db.commit()
        cls.db.close()

    def setUp(self):
        self.verification_service = OCRVerificationService()
        self.prescription_service = PrescriptionIntelligenceService()
        self.universal_service = UniversalDocumentAnalysisService()

    # ---------------- 1. MULTI-MODEL OCR COMPARISON TESTS ----------------

    def test_multi_model_ocr_comparison_matching_and_conflicts(self):
        """
        Verify multi-model comparison across Gemini, PaddleOCR, TrOCR, and PP-Structure:
        - Detects matching consensus lines
        - Detects conflicting drug names (e.g. Metformin vs Melformin)
        - Detects missing lines
        - Enforces that model consensus does not equate to absolute correctness
        """
        # Model 1: Gemini Vision
        resp_gemini = StandardizedOCRResponse(
            model_name="gemini_vision",
            document_type="medical_prescription",
            extracted_text="Patient: Alice Walker\nMetformin 500mg twice daily\nAmlodipine 5mg once daily",
            regions=[
                OCRRegion(text="Patient: Alice Walker", bounding_box=[50, 100, 200, 30]),
                OCRRegion(text="Metformin 500mg twice daily", bounding_box=[50, 150, 250, 35]),
                OCRRegion(text="Amlodipine 5mg once daily", bounding_box=[50, 200, 240, 35]),
            ],
            confidence=None,  # Gemini doesn't have native calibrated confidence
            processing_time=1.2,
            status="success"
        )

        # Model 2: TrOCR (Handwriting specialist - slight divergence on handwritten name)
        resp_trocr = StandardizedOCRResponse(
            model_name="microsoft_trocr",
            document_type="medical_prescription",
            extracted_text="Patient: Alice Walker\nMelformin 500mg twice daily\nAmlodipine 5mg once daily",
            regions=[
                OCRRegion(text="Patient: Alice Walker", bounding_box=[50, 100, 200, 30], confidence=0.96),
                OCRRegion(text="Melformin 500mg twice daily", bounding_box=[50, 150, 250, 35], confidence=0.72),
                OCRRegion(text="Amlodipine 5mg once daily", bounding_box=[50, 200, 240, 35], confidence=0.94),
            ],
            confidence=0.87,
            processing_time=0.8,
            status="success"
        )

        # Model 3: PaddleOCR
        resp_paddle = StandardizedOCRResponse(
            model_name="paddleocr_pp_ocr_v5",
            document_type="medical_prescription",
            extracted_text="Patient: Alice Walker\nMetformin 500mg twice daily\nAmlodipine 5mg once daily\nRefill: 2 Times",
            regions=[],
            confidence=0.98,
            processing_time=0.4,
            status="success"
        )

        models = {
            "gemini_vision": resp_gemini,
            "microsoft_trocr": resp_trocr,
            "paddleocr_pp_ocr_v5": resp_paddle
        }

        report = self.verification_service.verify_and_compare(models, document_type="medical_prescription")
        self.assertIsInstance(report, ModelComparisonReport)
        self.assertEqual(len(report.models_compared), 3)

        # Check matching text
        self.assertTrue(any("Alice Walker" in match for match in report.matching_text))

        # Check conflicting text (Metformin vs Melformin)
        self.assertTrue(len(report.conflicting_segments) >= 1)
        conflict = next(s for s in report.conflicting_segments if "Metformin" in s.primary_reading or "Melformin" in s.primary_reading)
        self.assertIn("Melformin 500mg twice daily", conflict.alternative_readings)
        self.assertTrue(conflict.requires_human_verification)
        self.assertEqual(conflict.confidence_level, ConfidenceLevel.HUMAN_VERIFICATION_REQUIRED)

        # Check missing text (Refill: 2 Times captured by PaddleOCR, omitted by others)
        self.assertTrue(any("Refill: 2 Times" in m["text"] for m in report.missing_text))

        # Check safety disclaimer
        self.assertIn("Model consensus does NOT guarantee factual or medical correctness", report.safety_disclaimer)

    def test_confidence_and_uncertainty_calibration(self):
        """
        Verify that models with calibrated confidence retain it, while uncalibrated
        models receive clearly labeled heuristic estimates.
        """
        resp_paddle = StandardizedOCRResponse(
            model_name="paddleocr_pp_ocr_v5",
            document_type="printed_document",
            extracted_text="Total Amount: $500.00",
            regions=[OCRRegion(text="Total Amount: $500.00", bounding_box=[10, 10, 100, 20], confidence=0.99)],
            confidence=0.99,
            processing_time=0.2,
            status="success"
        )

        report = self.verification_service.verify_and_compare(
            {"paddleocr_pp_ocr_v5": resp_paddle},
            document_type="invoice"
        )
        self.assertEqual(len(report.segments), 1)
        seg = report.segments[0]
        self.assertEqual(seg.confidence_type, ConfidenceType.CALIBRATED)
        self.assertEqual(seg.confidence_level, ConfidenceLevel.HIGH)
        self.assertAlmostEqual(seg.calibrated_confidence, 0.99, places=2)

    def test_unreadable_and_garbled_detection(self):
        """Verify heavily garbled symbols trigger UNREADABLE and human verification."""
        resp_garbled = StandardizedOCRResponse(
            model_name="paddleocr_pp_ocr_v5",
            document_type="printed_document",
            extracted_text="???^^^~~~~###",
            confidence=0.15,
            processing_time=0.1,
            status="degraded"
        )
        report = self.verification_service.verify_and_compare(
            {"paddleocr_pp_ocr_v5": resp_garbled},
            document_type="printed_document"
        )
        self.assertEqual(len(report.segments), 1)
        seg = report.segments[0]
        self.assertEqual(seg.confidence_level, ConfidenceLevel.UNREADABLE)
        self.assertTrue(seg.requires_human_verification)

    # ---------------- 2. PRESCRIPTION INTELLIGENCE TESTS ----------------

    async def test_prescription_intelligence_workflow(self):
        """
        Verify specialized prescription analysis:
        - Extracts patient and doctor info
        - Extracts medicine, strength, dosage, frequency, instructions without guessing
        - Preserves original text
        - Mandates pharmacist verification
        - Prohibits automated substitutions
        """
        rx_text = (
            "Dr. David Martinez, MD\n"
            "City Care Hospital\n"
            "Patient: Sarah Connor, 28 Y / F\n"
            "Diagnosis: Bacterial Pharyngitis\n"
            "Rx:\n"
            "Amoxicillin 500mg - 1 capsule three times daily for 7 days after food\n"
            "Paracetamol 650mg - 1 tablet as needed for fever"
        )

        report = await self.prescription_service.analyze_prescription(rx_text, document_id="rx_doc_101")
        self.assertIsInstance(report, PrescriptionAnalysisReport)
        self.assertTrue(report.human_verification_mandated)
        self.assertIn("Automated medication substitution is strictly prohibited", report.clinical_safety_notice)

        # Check medications
        self.assertTrue(len(report.medications) >= 1)
        med1 = report.medications[0]
        self.assertEqual(med1.medicine_name, "Amoxicillin")
        self.assertEqual(med1.strength, "500mg")
        self.assertIn("Amoxicillin", med1.original_text)

    # ---------------- 3. UNIVERSAL DOCUMENT ANALYSIS TESTS ----------------

    async def test_universal_document_analysis_adaptation(self):
        """
        Verify universal document analysis adapts to document classification,
        generating summary, key findings, dates, action items, and warnings.
        """
        invoice_text = (
            "INVOICE #INV-5542\n"
            "Date: 2026-11-20\n"
            "Due Date: 2026-12-05\n"
            "Vendor: CloudTech Systems\n"
            "Customer: Stark Enterprises\n"
            "Total Due: $4500.00\n"
            "Notice: Overdue balances will incur a 2% late penalty."
        )

        analysis = await self.universal_service.analyze_document(
            document_text=invoice_text,
            document_id="inv_doc_55",
            document_name="Invoice_CloudTech.txt",
            document_classification="invoice"
        )

        self.assertIsInstance(analysis, UniversalAnalysisReport)
        self.assertEqual(analysis.document_classification, "invoice")
        self.assertTrue(len(analysis.key_findings) >= 1)
        self.assertTrue(len(analysis.action_items) >= 1)
        self.assertTrue(any("due date" in act.lower() or "payment" in act.lower() for act in analysis.action_items))
        self.assertTrue(len(analysis.source_citations) >= 1)

    # ---------------- 4. PHASE 4 REST ENDPOINT TESTS ----------------

    @patch("app.ai.ocr_model_router.OCRModelRouter._execute_single_engine")
    def test_api_verify_ocr_models(self, mock_exec):
        """Test POST /api/v1/ocr/verify"""
        async def fake_exec(engine, img, doc_type):
            return StandardizedOCRResponse(
                model_name=engine,
                document_type=doc_type,
                extracted_text="Metformin 500mg twice daily",
                confidence=0.96,
                processing_time=0.05,
                status="success"
            )
        mock_exec.side_effect = fake_exec
        payload = {
            "document_id": self.test_doc.id,
            "document_type": "medical_prescription"
        }
        res = self.client.post("/api/v1/ocr/verify", data=payload, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("models_compared", data)
        self.assertIn("consensus_count", data)
        self.assertIn("safety_disclaimer", data)

    @patch("app.ai.ocr_model_router.OCRModelRouter._execute_single_engine")
    def test_api_analyze_prescription(self, mock_exec):
        """Test POST /api/v1/ocr/prescriptions/analyze"""
        async def fake_exec(engine, img, doc_type):
            return StandardizedOCRResponse(
                model_name=engine,
                document_type=doc_type,
                extracted_text="Rx:\n1. Metformin 500mg - 1 tablet twice daily",
                confidence=0.95,
                processing_time=0.05,
                status="success"
            )
        mock_exec.side_effect = fake_exec
        payload = {
            "document_id": self.test_doc.id
        }
        res = self.client.post("/api/v1/ocr/prescriptions/analyze", data=payload, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("medications", data)
        self.assertIn("clinical_safety_notice", data)
        self.assertTrue(data.get("human_verification_mandated"))

    def test_api_human_verification_signoff(self):
        """Test POST /api/v1/ocr/documents/{document_id}/clinical-verification"""
        payload = {
            "is_approved": True,
            "reviewer_notes": "Pharmacist Dr. Watson verified Metformin 500mg against clinical database."
        }
        res = self.client.post(
            f"/api/v1/ocr/documents/{self.test_doc.id}/clinical-verification",
            json=payload,
            headers=self.headers
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertTrue(data.get("human_verified"))
        self.assertEqual(data.get("verified_by"), self.user.email)

    @patch("app.services.table_extraction_service.TableExtractionService.extract_tables", return_value=[])
    def test_api_get_universal_analysis(self, mock_tables):
        """Test GET /api/v1/documents/{document_id}/analysis"""
        res = self.client.get(
            f"/api/v1/documents/{self.test_doc.id}/analysis",
            headers=self.headers
        )
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("summary", data.get("data", {}))
        self.assertIn("key_findings", data.get("data", {}))
        self.assertIn("action_items", data.get("data", {}))


if __name__ == "__main__":
    unittest.main()
