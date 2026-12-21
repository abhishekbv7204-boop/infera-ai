import unittest
import os
import io
import fitz
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal, Base, engine
from app.models.domain import User, Document, DocumentPage, OCRRegion, OCRCorrection, DocumentStatus

class TestPhase5FinalIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        Base.metadata.create_all(bind=engine)
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Clean or ensure test user exists
        test_user = cls.db.query(User).filter(User.email == "phase5_test@cognivue.ai").first()
        if not test_user:
            test_user = User(
                id="phase5_user_id",
                email="phase5_test@cognivue.ai",
                hashed_password="mock_hashed_pw",
                name="Phase 5 Test User"
            )
            cls.db.add(test_user)
            cls.db.commit()
            cls.db.refresh(test_user)
        cls.user_id = test_user.id

        # Create sample PDF file for testing page image rendering
        cls.sample_pdf_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "sample_phase5_test.pdf"))
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text((50, 72), "INFERA Universal Multimodal Document Intelligence Platform Phase 5 Test Page")
        doc.save(cls.sample_pdf_path)
        doc.close()

        # Create test document
        test_doc = Document(
            id="phase5_doc_id",
            user_id=cls.user_id,
            name="phase5_test.pdf",
            file_name="phase5_test.pdf",
            mime_type="application/pdf",
            storage_path=cls.sample_pdf_path,
            file_size=1024,
            status=DocumentStatus.READY,
            page_count=1
        )
        cls.db.merge(test_doc)

        # Create test OCR region
        test_region = OCRRegion(
            id="phase5_region_id",
            document_id="phase5_doc_id",
            page_number=1,
            text="Amoxicilln 500mg",
            confidence=0.82,
            region_type="handwriting",
            x=0.1,
            y=0.1,
            width=0.4,
            height=0.05,
            metadata_={"engine": "paddleocr"}
        )
        cls.db.merge(test_region)
        cls.db.commit()

    @classmethod
    def tearDownClass(cls):
        cls.db.query(OCRCorrection).filter(OCRCorrection.document_id == "phase5_doc_id").delete()
        cls.db.query(OCRRegion).filter(OCRRegion.document_id == "phase5_doc_id").delete()
        cls.db.query(Document).filter(Document.id == "phase5_doc_id").delete()
        cls.db.query(User).filter(User.id == "phase5_user_id").delete()
        cls.db.commit()
        cls.db.close()
        if os.path.exists(cls.sample_pdf_path):
            try:
                os.remove(cls.sample_pdf_path)
            except Exception:
                pass

    def test_dashboard_stats_overview(self):
        """Verify GET /api/v1/documents/stats/overview returns real database telemetry."""
        from app.api.v1.endpoints.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: self.db.query(User).filter(User.id == self.user_id).first()
        try:
            resp = self.client.get("/api/v1/documents/stats/overview")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertIn("total_documents", data)
            self.assertIn("ready_documents", data)
            self.assertIn("failed_documents", data)
            self.assertIn("ocr_model_usage", data)
            self.assertIn("document_categories", data)
            self.assertGreaterEqual(data["total_documents"], 1)
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    def test_document_page_image_rendering(self):
        """Verify GET /api/v1/documents/{id}/pages/{page_number}/image renders high-res PNG."""
        from app.api.v1.endpoints.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: self.db.query(User).filter(User.id == self.user_id).first()
        try:
            resp = self.client.get("/api/v1/documents/phase5_doc_id/pages/1/image")
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.headers["content-type"], "image/png")
            self.assertGreater(len(resp.content), 100)
        finally:
            app.dependency_overrides.pop(get_current_user, None)

    def test_ocr_human_correction_persistence(self):
        """Verify POST & GET /api/v1/ocr/documents/{document_id}/corrections preserves audit trail."""
        from app.api.v1.endpoints.auth import get_current_user
        app.dependency_overrides[get_current_user] = lambda: self.db.query(User).filter(User.id == self.user_id).first()
        try:
            payload = {
                "region_id": "phase5_region_id",
                "page_number": 1,
                "original_text": "Amoxicilln 500mg",
                "corrected_text": "Amoxicillin 500mg PO TID",
                "notes": "Corrected typo in antibiotic name and added frequency."
            }
            post_resp = self.client.post("/api/v1/ocr/documents/phase5_doc_id/corrections", json=payload)
            self.assertEqual(post_resp.status_code, 200)
            post_data = post_resp.json()
            self.assertEqual(post_data["corrected_text"], "Amoxicillin 500mg PO TID")
            self.assertIsNotNone(post_data.get("correction_id"))

            # Verify GET returns the persisted correction
            get_resp = self.client.get("/api/v1/ocr/documents/phase5_doc_id/corrections")
            self.assertEqual(get_resp.status_code, 200)
            data = get_resp.json()
            corrections = data.get("corrections", [])
            self.assertGreaterEqual(len(corrections), 1)
            found = any(c["corrected_text"] == "Amoxicillin 500mg PO TID" for c in corrections)
            self.assertTrue(found)
        finally:
            app.dependency_overrides.pop(get_current_user, None)

if __name__ == "__main__":
    unittest.main()
