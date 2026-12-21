import os
import sys
import unittest
from fastapi.testclient import TestClient

backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from app.main import app
from app.core.database import SessionLocal
from app.models.domain import User, Document, DocumentPage, DocumentChunk, ChunkType
from app.core.security import create_access_token


class TestPhase3ApiEndpoints(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)
        cls.db = SessionLocal()

        # Ensure demo admin user exists
        cls.user = cls.db.query(User).filter(User.email == "admin@infera.ai").first()
        if not cls.user:
            cls.user = User(
                email="admin@infera.ai",
                name="Admin User",
                hashed_password="mock_password"
            )
            cls.db.add(cls.user)
            cls.db.commit()
            cls.db.refresh(cls.user)

        cls.token = create_access_token(data={"sub": cls.user.id})
        cls.headers = {"Authorization": f"Bearer {cls.token}"}

        # Create a test document with page and chunks
        cls.test_doc = Document(
            user_id=cls.user.id,
            name="Clinical_Invoice_Test.txt",
            file_name="Clinical_Invoice_Test.txt",
            mime_type="text/plain",
            file_size=2048,
            storage_path=os.path.abspath(__file__),  # existing file path on disk
            document_type="invoice"
        )
        cls.db.add(cls.test_doc)
        cls.db.commit()
        cls.db.refresh(cls.test_doc)

        cls.page = DocumentPage(
            document_id=cls.test_doc.id,
            page_number=1,
            text=(
                "# INVOICE #INV-9021\n"
                "Date: 2026-11-25\n"
                "Vendor: Global Diagnostics Ltd\n\n"
                "| Test Name | Quantity | Price | Total |\n"
                "| Lipid Profile | 1 | $75.00 | $75.00 |\n"
                "| Fasting Blood Sugar | 1 | $25.00 | $25.00 |\n\n"
                "Total: $100.00"
            )
        )
        cls.db.add(cls.page)
        cls.db.commit()
        cls.db.refresh(cls.page)

        cls.chunk = DocumentChunk(
            document_id=cls.test_doc.id,
            page_id=cls.page.id,
            content=cls.page.text,
            chunk_type=ChunkType.TEXT,
            metadata_={"page_number": 1, "section": "Invoice Summary"}
        )
        cls.db.add(cls.chunk)
        cls.db.commit()

    @classmethod
    def tearDownClass(cls):
        # Cleanup test document and associated entities
        from app.models.domain import Entity, Fact, Relationship
        cls.db.query(Entity).filter(Entity.document_id == cls.test_doc.id).delete()
        cls.db.query(Fact).filter(Fact.document_id == cls.test_doc.id).delete()
        cls.db.query(Relationship).filter(Relationship.document_id == cls.test_doc.id).delete()
        cls.db.query(DocumentChunk).filter(DocumentChunk.document_id == cls.test_doc.id).delete()
        cls.db.query(DocumentPage).filter(DocumentPage.document_id == cls.test_doc.id).delete()
        cls.db.query(Document).filter(Document.id == cls.test_doc.id).delete()
        cls.db.commit()
        cls.db.close()

    def test_get_preset_schemas(self):
        """Test GET /api/v1/extract/schemas/presets"""
        res = self.client.get("/api/v1/extract/schemas/presets", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("invoice", data["data"]["available_presets"])
        self.assertIn("medical_prescription", data["data"]["available_presets"])
        self.assertIn("medical_report", data["data"]["available_presets"])

    def test_post_extract_schema_preset(self):
        """Test POST /api/v1/extract/schema with preset"""
        payload = {
            "document_id": self.test_doc.id,
            "preset": "invoice"
        }
        res = self.client.post("/api/v1/extract/schema", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("invoice_number", data.get("data", {}))

    def test_post_extract_tables(self):
        """Test POST /api/v1/extract/tables"""
        payload = {
            "document_id": self.test_doc.id,
            "output_format": "json"
        }
        res = self.client.post("/api/v1/extract/tables", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("tables", data.get("data", {}))

    def test_post_extract_entities(self):
        """Test POST /api/v1/extract/entities"""
        payload = {
            "document_id": self.test_doc.id
        }
        res = self.client.post("/api/v1/extract/entities", json=payload, headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("entities", data.get("data", {}))
        self.assertIn("facts", data.get("data", {}))

    def test_get_document_structure(self):
        """Test GET /api/v1/documents/{id}/structure"""
        res = self.client.get(f"/api/v1/documents/{self.test_doc.id}/structure", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("hierarchy", data.get("data", {}))
        self.assertIn("pages", data.get("data", {}))

    def test_get_document_knowledge(self):
        """Test GET /api/v1/documents/{id}/knowledge"""
        res = self.client.get(f"/api/v1/documents/{self.test_doc.id}/knowledge", headers=self.headers)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("success"))
        self.assertIn("entities", data.get("data", {}))
        self.assertIn("facts", data.get("data", {}))


if __name__ == "__main__":
    unittest.main()
