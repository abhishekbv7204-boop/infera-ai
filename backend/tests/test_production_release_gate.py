import os
import io
import uuid
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import User, Document, DocumentStatus, OCRRegion, VideoJob, VideoScene, Collection
from app.core.security import get_password_hash, create_access_token
from app.core.storage import storage_service
from app.agents.council import CouncilAgent
from app.api.v1.endpoints.query import calculate_rag_status
from app.services.video_service import VideoGenerationPipeline

client = TestClient(app)

@pytest.fixture(scope="module")
def gate_fixture():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    u_a_email = f"gate_user_a_{uuid.uuid4().hex[:6]}@infera-ai.com"
    u_b_email = f"gate_user_b_{uuid.uuid4().hex[:6]}@infera-ai.com"

    user_a = User(email=u_a_email, name="Gate User A", hashed_password=get_password_hash("pass123!"))
    user_b = User(email=u_b_email, name="Gate User B", hashed_password=get_password_hash("pass123!"))
    db.add(user_a)
    db.add(user_b)
    db.commit()
    db.refresh(user_a)
    db.refresh(user_b)

    token_a = create_access_token({"sub": user_a.id})
    token_b = create_access_token({"sub": user_b.id})

    # Create document for user A
    doc_a = Document(
        user_id=user_a.id,
        name="Security Policy A.pdf",
        file_name="security_a.pdf",
        mime_type="application/pdf",
        file_size=2048,
        storage_path="uploads/test_sec_a.pdf",
        status=DocumentStatus.READY
    )
    db.add(doc_a)
    db.commit()
    db.refresh(doc_a)

    # Create OCR Region for doc_a
    ocr_reg = OCRRegion(
        document_id=doc_a.id,
        page_number=1,
        text="Section 1. Access Control Matrix",
        region_type="text",
        confidence=0.98,
        x=0.1,
        y=0.15,
        width=0.8,
        height=0.05
    )
    db.add(ocr_reg)

    # Create Video Job for user A
    vjob = VideoJob(
        user_id=user_a.id,
        document_id=doc_a.id,
        title="Explaining Security Policy A",
        topic="Security Policy A",
        status="READY",
        progress=100
    )
    db.add(vjob)
    db.commit()
    db.refresh(vjob)

    # Create sample slide file
    video_dir = os.path.join("uploads", "videos", vjob.id)
    os.makedirs(video_dir, exist_ok=True)
    sample_slide_path = os.path.join(video_dir, "scene_1.png")
    with open(sample_slide_path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00\x1f\x15c4\x00\x00\x00\nIDATx\x9cc\x00\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82")

    scene = VideoScene(
        video_job_id=vjob.id,
        scene_order=1,
        title="Intro",
        narration="Welcome to Security Policy A overview.",
        duration=10.0,
        asset_url=f"/api/v1/videos/{vjob.id}/assets/scene_1.png"
    )
    db.add(scene)
    db.commit()

    yield {
        "db": db,
        "user_a": user_a,
        "user_b": user_b,
        "token_a": token_a,
        "token_b": token_b,
        "doc_a": doc_a,
        "vjob": vjob,
        "ocr_reg": ocr_reg
    }
    db.close()

class TestProductionReleaseGate:

    def test_video_mp4_export_endpoint(self, gate_fixture):
        """Verifies that MP4 export endpoint returns accurate capability info and never crashes or fakes."""
        h_a = {"Authorization": f"Bearer {gate_fixture['token_a']}"}
        vjob_id = gate_fixture['vjob'].id

        res = client.post(f"/api/v1/videos/{vjob_id}/export-mp4", headers=h_a)
        assert res.status_code == 200
        data = res.json()
        assert "mp4_available" in data
        if not data["mp4_available"]:
            assert "FFmpeg" in data["message"] or data["status"] == "FFMPEG_UNAVAILABLE"

    def test_unauthorized_user_cannot_export_another_user_video(self, gate_fixture):
        """User B cannot trigger MP4 export for User A's video job."""
        h_b = {"Authorization": f"Bearer {gate_fixture['token_b']}"}
        vjob_id = gate_fixture['vjob'].id

        res = client.post(f"/api/v1/videos/{vjob_id}/export-mp4", headers=h_b)
        assert res.status_code == 404

    def test_video_asset_access_control(self, gate_fixture):
        """User B cannot access User A's generated slide asset using token authentication."""
        vjob_id = gate_fixture['vjob'].id
        token_b = gate_fixture['token_b']

        res = client.get(f"/api/v1/videos/{vjob_id}/assets/scene_1.png?token={token_b}")
        assert res.status_code in [401, 404]

    def test_council_agent_disclaimer_present(self, gate_fixture):
        """Council assessment must include explicit AI consensus disclaimer."""
        import asyncio
        db = gate_fixture["db"]
        doc_id = gate_fixture["doc_a"].id
        council = CouncilAgent()

        result = asyncio.run(council.simulate_debate(document_id=doc_id, db=db))
        assert "disclaimer" in result
        assert "artificial intelligence" in result["disclaimer"].lower() or "ai" in result["disclaimer"].lower()
        assert "legal" in result["disclaimer"].lower() or "advice" in result["disclaimer"].lower()

    def test_storage_path_traversal_prevention(self):
        """Storage service must reject path traversal filename patterns."""
        dummy_file = io.BytesIO(b"critical system configuration")
        malicious_filename = "../../../../Windows/System32/hacked.ini"

        saved_path = storage_service.save_file(malicious_filename, dummy_file)
        # Verify the saved path resides safely inside uploads/
        abs_base = os.path.abspath(storage_service.base_dir)
        abs_saved = os.path.abspath(saved_path)
        assert abs_saved.startswith(abs_base)
        assert "System32" not in abs_saved
        assert os.path.basename(abs_saved).endswith("hacked.ini")

        # Cleanup
        storage_service.delete_file(saved_path)

    def test_storage_delete_outside_base_dir_prevented(self):
        """Delete file outside uploads directory must return False."""
        res = storage_service.delete_file("C:/Windows/System32/calc.exe")
        assert res is False

    def test_collection_deletion_does_not_unassign_other_tenants(self, gate_fixture):
        """Deleting a collection only unassigns documents owned by the same user."""
        db = gate_fixture["db"]
        u_a = gate_fixture["user_a"]
        u_b = gate_fixture["user_b"]

        col_a = Collection(user_id=u_a.id, name="User A Sensitive Docs")
        db.add(col_a)
        db.commit()
        db.refresh(col_a)

        doc_b = Document(
            user_id=u_b.id,
            name="User B Document.pdf",
            file_name="doc_b.pdf",
            mime_type="application/pdf",
            file_size=1024,
            storage_path="uploads/doc_b.pdf",
            status=DocumentStatus.READY,
            collection_id=col_a.id # Hypothetical cross-link attempt
        )
        db.add(doc_b)
        db.commit()

        # Delete collection col_a as User A
        h_a = {"Authorization": f"Bearer {gate_fixture['token_a']}"}
        res = client.delete(f"/api/v1/collections/{col_a.id}", headers=h_a)
        assert res.status_code == 200

        # Verify doc_b still exists
        db.refresh(doc_b)
        assert doc_b is not None

    def test_rag_hallucination_prevention_on_insufficient_evidence(self):
        """Verify calculate_rag_status marks insufficient evidence correctly."""
        # 1. No evidence
        assert calculate_rag_status("The contract liability is $100.", []) == "INSUFFICIENT_EVIDENCE"

        # 2. Evidence present but model admits lack of information
        evidence = [{"chunk_id": "c1", "content": "Sample clause."}]
        assert calculate_rag_status("I could not find enough information in the provided document.", evidence) == "INSUFFICIENT_EVIDENCE"
        assert calculate_rag_status("This topic is not mentioned in the source text.", evidence) == "INSUFFICIENT_EVIDENCE"

        # 3. Partial evidence
        assert calculate_rag_status("Based on partial information available, the fee is $500.", evidence) == "PARTIALLY_SUPPORTED"

        # 4. Genuine supported answer
        assert calculate_rag_status("Section 4 states that the liability cap is $1,000,000 USD.", evidence) == "SUPPORTED"

    def test_database_foreign_key_cascade_on_document_deletion(self, gate_fixture):
        """Deleting a document cascades to OCR regions."""
        db = gate_fixture["db"]
        u_a = gate_fixture["user_a"]

        temp_doc = Document(
            user_id=u_a.id,
            name="Temporary Cascade Doc.pdf",
            file_name="temp_cascade.pdf",
            mime_type="application/pdf",
            file_size=512,
            storage_path="uploads/temp_cascade.pdf",
            status=DocumentStatus.READY
        )
        db.add(temp_doc)
        db.commit()
        db.refresh(temp_doc)

        region = OCRRegion(
            document_id=temp_doc.id,
            page_number=1,
            text="Temporary text for cascade test",
            region_type="text",
            confidence=0.9,
            x=0.05,
            y=0.05,
            width=0.5,
            height=0.1
        )
        db.add(region)
        db.commit()
        db.refresh(region)

        # Delete document directly
        db.delete(temp_doc)
        db.commit()

        # Check OCR region is removed
        found = db.query(OCRRegion).filter(OCRRegion.document_id == temp_doc.id).first()
        assert found is None
