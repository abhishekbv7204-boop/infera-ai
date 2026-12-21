import json
import os
import tempfile
import pytest
import pymupdf as fitz
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import (
    User,
    Document,
    DocumentChunk,
    DocumentPage,
    Conversation,
    Message,
    ChunkType,
    DocumentStatus
)
from app.core.security import get_password_hash
from app.processing.extractors import PDFExtractor, ImageExtractor


# ---------------------------------------------------------
# Test Helpers & Fixtures
# ---------------------------------------------------------

def _create_png_bytes(width=50, height=50) -> bytes:
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, width, height), 0)
    return pix.tobytes("png")


def _create_jpg_bytes(width=50, height=50) -> bytes:
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, width, height), 0)
    return pix.tobytes("jpg")


def _create_native_pdf_bytes(text: str = "Native digital text in PDF.") -> bytes:
    doc = fitz.open()
    pg = doc.new_page()
    pg.insert_text((72, 72), text, fontsize=12)
    return doc.tobytes()


def _create_scanned_pdf_bytes(width=100, height=100) -> bytes:
    doc = fitz.open()
    pg = doc.new_page()
    png_bytes = _create_png_bytes(width, height)
    pg.insert_image(fitz.Rect(0, 0, pg.rect.width, pg.rect.height), stream=png_bytes)
    return doc.tobytes()


@pytest.fixture(scope="module")
def setup_db_and_users():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # User A
    user_a = db.query(User).filter(User.email == "phase1_user_a@example.com").first()
    if not user_a:
        user_a = User(
            email="phase1_user_a@example.com",
            hashed_password=get_password_hash("password123"),
            name="Phase1 User A"
        )
        db.add(user_a)
        db.commit()
        db.refresh(user_a)

    # User B
    user_b = db.query(User).filter(User.email == "phase1_user_b@example.com").first()
    if not user_b:
        user_b = User(
            email="phase1_user_b@example.com",
            hashed_password=get_password_hash("password123"),
            name="Phase1 User B"
        )
        db.add(user_b)
        db.commit()
        db.refresh(user_b)

    client = TestClient(app)

    token_a = client.post(
        "/api/v1/auth/login",
        json={"email": "phase1_user_a@example.com", "password": "password123"}
    ).json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    token_b = client.post(
        "/api/v1/auth/login",
        json={"email": "phase1_user_b@example.com", "password": "password123"}
    ).json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    yield {
        "db": db,
        "client": client,
        "user_a": user_a,
        "headers_a": headers_a,
        "user_b": user_b,
        "headers_b": headers_b,
    }
    db.close()


def _create_test_document(db, user_id: str, content: str, name: str = "Test Doc"):
    doc = Document(
        user_id=user_id,
        name=name,
        file_name=f"{name.lower().replace(' ', '_')}.txt",
        mime_type="text/plain",
        file_size=len(content),
        storage_path=f"/tmp/{name.lower().replace(' ', '_')}.txt",
        status=DocumentStatus.READY
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    page = DocumentPage(
        document_id=doc.id,
        page_number=1,
        text=content
    )
    db.add(page)
    db.commit()
    db.refresh(page)

    chunk = DocumentChunk(
        document_id=doc.id,
        page_id=page.id,
        content=content,
        chunk_type=ChunkType.TEXT,
        embedding=[0.05] * 768
    )
    db.add(chunk)
    db.commit()
    db.refresh(chunk)
    return doc


def _parse_sse_events(raw_text: str):
    """Parses raw text containing SSE data: lines into JSON objects."""
    events = []
    for line in raw_text.splitlines():
        line = line.strip()
        if line.startswith("data: "):
            try:
                events.append(json.loads(line[6:]))
            except json.JSONDecodeError:
                pass
    return events


# ---------------------------------------------------------
# Test Requirement 1: RAG Status Bug Fix
# ---------------------------------------------------------
class TestRagStatusBug:
    def test_rag_status_supported(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        doc = _create_test_document(db, ctx["user_a"].id, "Quantum computing harnesses superposition and entanglement.")

        with patch("app.api.v1.endpoints.query.ai_provider.generate", new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = "Quantum computing uses superposition to achieve parallel computation."
            res = client.post(
                "/api/v1/query/",
                headers=headers,
                json={"query": "What does quantum computing use?", "document_ids": [doc.id]}
            )
            assert res.status_code == 200
            data = res.json()
            assert data["status"] == "SUPPORTED"
            assert "superposition" in data["answer"]
            assert len(data["evidence"]) > 0

    def test_rag_status_insufficient_evidence_when_chunks_empty(self, setup_db_and_users):
        ctx = setup_db_and_users
        client, headers = ctx["client"], ctx["headers_a"]

        res = client.post(
            "/api/v1/query/",
            headers=headers,
            json={"query": "Unknown query with no documents", "document_ids": []}
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "INSUFFICIENT_EVIDENCE"
        assert "couldn't find enough information" in data["answer"].lower()

    def test_rag_status_insufficient_evidence_when_llm_answers_unsupported(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        doc = _create_test_document(db, ctx["user_a"].id, "Photosynthesis takes place in chloroplasts.")

        with patch("app.api.v1.endpoints.query.ai_provider.generate", new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = "I couldn't find enough information in the selected documents to answer this confidently."
            res = client.post(
                "/api/v1/query/",
                headers=headers,
                json={"query": "What is the speed of light?", "document_ids": [doc.id]}
            )
            assert res.status_code == 200
            data = res.json()
            assert data["status"] == "INSUFFICIENT_EVIDENCE"

    def test_rag_status_error_on_exception(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        doc = _create_test_document(db, ctx["user_a"].id, "Cell biology principles.")

        with patch("app.api.v1.endpoints.query.ai_provider.generate", new_callable=AsyncMock) as mock_gen:
            mock_gen.side_effect = RuntimeError("AI service timeout")
            res = client.post(
                "/api/v1/query/",
                headers=headers,
                json={"query": "Tell me about biology", "document_ids": [doc.id]}
            )
            assert res.status_code == 200
            data = res.json()
            assert data["status"] == "ERROR"
            assert "error communicating with the AI service" in data["answer"]


# ---------------------------------------------------------
# Test Requirement 2: Real Image OCR Extraction
# ---------------------------------------------------------
class TestRealImageOCR:
    def test_image_ocr_png_success(self, tmp_path):
        png_path = tmp_path / "receipt.png"
        png_path.write_bytes(_create_png_bytes(200, 100))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Invoice #1094\nVendor: Acme Corp\nTotal: $1,250.00"
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            extractor = ImageExtractor()
            result = extractor.extract(str(png_path))

            assert len(result) == 1
            page = result[0]
            assert page["page_number"] == 1
            assert "Invoice #1094" in page["text"]
            assert "Acme Corp" in page["text"]
            assert page["metadata"]["extraction_method"] == "ocr"
            assert page["metadata"]["mime_type"] == "image/png"
            assert page["metadata"]["width"] > 0
            assert page["metadata"]["height"] > 0
            assert mock_provider.generate_from_image.called

    def test_image_ocr_jpeg_success(self, tmp_path):
        jpg_path = tmp_path / "photo.jpg"
        jpg_path.write_bytes(_create_jpg_bytes(150, 150))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Meeting Notes: Phase 1 release timeline confirmed."
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            extractor = ImageExtractor()
            result = extractor.extract(str(jpg_path))

            assert len(result) == 1
            assert "Meeting Notes" in result[0]["text"]
            assert result[0]["metadata"]["mime_type"] == "image/jpeg"

    def test_image_ocr_never_returns_placeholder_mock(self, tmp_path):
        png_path = tmp_path / "valid.png"
        png_path.write_bytes(_create_png_bytes(50, 50))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Clean genuine OCR text extracted."
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            extractor = ImageExtractor()
            result = extractor.extract(str(png_path))
            assert "[Image content placeholder]" not in result[0]["text"]
            assert "placeholder" not in result[0]["text"].lower()


# ---------------------------------------------------------
# Test Requirement 3: Scanned PDF OCR
# ---------------------------------------------------------
class TestScannedPdfOCR:
    def test_scanned_pdf_triggers_vision_ocr(self, tmp_path):
        pdf_path = tmp_path / "scanned_doc.pdf"
        pdf_path.write_bytes(_create_scanned_pdf_bytes(100, 100))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Scanned Contract Agreement between Party A and Party B."
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            extractor = PDFExtractor()
            result = extractor.extract(str(pdf_path))

            assert len(result) == 1
            page = result[0]
            assert page["page_number"] == 1
            assert "Scanned Contract Agreement" in page["text"]
            assert page["metadata"]["extraction_method"] == "ocr"
            assert mock_provider.generate_from_image.called


# ---------------------------------------------------------
# Test Requirement 4: Native-text PDF Skips OCR
# ---------------------------------------------------------
class TestNativePdfSkipsOCR:
    def test_native_pdf_does_not_call_ocr(self, tmp_path):
        pdf_path = tmp_path / "digital_doc.pdf"
        native_text = "This is a digital PDF containing selectable native text."
        pdf_path.write_bytes(_create_native_pdf_bytes(native_text))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock()

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            extractor = PDFExtractor()
            result = extractor.extract(str(pdf_path))

            assert len(result) == 1
            assert "selectable native text" in result[0]["text"]
            assert result[0]["metadata"]["extraction_method"] == "native"
            # Verify OCR was skipped because native text was present
            assert mock_provider.generate_from_image.call_count == 0


# ---------------------------------------------------------
# Test Requirement 5: OCR Provider Failures & Invalid File Validation
# ---------------------------------------------------------
class TestOCRFailureAndValidation:
    def test_image_nonexistent_file_raises_value_error(self):
        with pytest.raises(ValueError, match="not found"):
            ImageExtractor().extract("/nonexistent/path/image.png")

    def test_image_empty_file_raises_value_error(self, tmp_path):
        empty_path = tmp_path / "empty.png"
        empty_path.write_bytes(b"")
        with pytest.raises(ValueError, match="empty"):
            ImageExtractor().extract(str(empty_path))

    def test_image_corrupt_bytes_raises_value_error(self, tmp_path):
        corrupt_path = tmp_path / "corrupt.png"
        corrupt_path.write_bytes(b"\x89PNG\r\n\x1a\nCorruptedHeaderTrashData")
        with pytest.raises(ValueError, match="Invalid or corrupted image"):
            ImageExtractor().extract(str(corrupt_path))

    def test_image_ocr_provider_failure_raises_value_error(self, tmp_path):
        png_path = tmp_path / "valid.png"
        png_path.write_bytes(_create_png_bytes(50, 50))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(side_effect=RuntimeError("Gemini API connection error"))

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            with pytest.raises(ValueError, match="Image OCR extraction failed"):
                ImageExtractor().extract(str(png_path))


# ---------------------------------------------------------
# Test Requirement 6: SSE Event Formatting
# ---------------------------------------------------------
class TestSSEEventFormatting:
    def test_conversation_stream_event_formatting(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        user = ctx["user_a"]

        conv = Conversation(user_id=user.id, title="SSE Formatting Test")
        db.add(conv)
        db.commit()
        db.refresh(conv)

        doc = _create_test_document(db, user.id, "Context for SSE stream testing.")

        async def mock_stream(*args, **kwargs):
            yield "Token1 "
            yield "Token2 "
            yield "Token3."

        with patch("app.api.v1.endpoints.conversations.ai_provider.generate_stream", side_effect=mock_stream):
            res = client.post(
                f"/api/v1/conversations/{conv.id}/messages/stream",
                headers=headers,
                json={"content": "Stream this message"}
            )
            assert res.status_code == 200
            assert "text/event-stream" in res.headers["content-type"]

            events = _parse_sse_events(res.text)
            event_types = [e.get("event") for e in events]

            assert "start" in event_types
            assert "chunk" in event_types
            assert "done" in event_types

            # Validate start event structure
            start_event = next(e for e in events if e.get("event") == "start")
            assert "evidence" in start_event
            assert isinstance(start_event["evidence"], list)

            # Validate chunk events
            chunks = [e["text"] for e in events if e.get("event") == "chunk"]
            assert chunks == ["Token1 ", "Token2 ", "Token3."]

            # Validate done event structure
            done_event = next(e for e in events if e.get("event") == "done")
            assert done_event["answer"] == "Token1 Token2 Token3."
            assert done_event["status"] == "SUPPORTED"

    def test_query_stream_event_formatting(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        doc = _create_test_document(db, ctx["user_a"].id, "Knowledge query stream context.")

        async def mock_stream(*args, **kwargs):
            yield "Streamed "
            yield "query answer."

        with patch("app.api.v1.endpoints.query.ai_provider.generate_stream", side_effect=mock_stream):
            res = client.post(
                "/api/v1/query/stream",
                headers=headers,
                json={"query": "Test query stream", "document_ids": [doc.id]}
            )
            assert res.status_code == 200
            assert "text/event-stream" in res.headers["content-type"]

            events = _parse_sse_events(res.text)
            assert any(e.get("event") == "start" for e in events)
            assert any(e.get("event") == "chunk" for e in events)
            done = next(e for e in events if e.get("event") == "done")
            assert done["answer"] == "Streamed query answer."


# ---------------------------------------------------------
# Test Requirement 7: Streaming Completion and Error Handling
# ---------------------------------------------------------
class TestStreamingCompletionAndErrors:
    def test_stream_error_event_emitted_on_exception(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        user = ctx["user_a"]

        conv = Conversation(user_id=user.id, title="Error Stream Test")
        db.add(conv)
        db.commit()
        db.refresh(conv)

        doc = _create_test_document(db, user.id, "Context before error.")

        async def failing_stream(*args, **kwargs):
            yield "Partial..."
            raise RuntimeError("Mid-stream connection abort")

        with patch("app.api.v1.endpoints.conversations.ai_provider.generate_stream", side_effect=failing_stream):
            res = client.post(
                f"/api/v1/conversations/{conv.id}/messages/stream",
                headers=headers,
                json={"content": "Trigger stream error"}
            )
            assert res.status_code == 200
            events = _parse_sse_events(res.text)
            error_event = next((e for e in events if e.get("event") == "error"), None)
            assert error_event is not None
            assert "error" in error_event["message"].lower()


# ---------------------------------------------------------
# Test Requirement 8: Conversation Persistence in SQLite
# ---------------------------------------------------------
class TestConversationPersistence:
    def test_stream_persists_user_and_assistant_messages(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        user = ctx["user_a"]

        conv = Conversation(user_id=user.id, title="Persistence Check")
        db.add(conv)
        db.commit()
        db.refresh(conv)

        doc = _create_test_document(db, user.id, "Persistence content for conversation.")

        async def mock_stream(*args, **kwargs):
            yield "Assistant "
            yield "persisted response."

        with patch("app.api.v1.endpoints.conversations.ai_provider.generate_stream", side_effect=mock_stream):
            res = client.post(
                f"/api/v1/conversations/{conv.id}/messages/stream",
                headers=headers,
                json={"content": "Persist this message please."}
            )
            assert res.status_code == 200

        # Query messages from DB directly to verify persistence
        db.expire_all()
        messages = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.created_at.asc()).all()

        assert len(messages) == 2
        user_msg, asst_msg = messages[0], messages[1]

        assert user_msg.role == "user"
        assert user_msg.content == "Persist this message please."

        assert asst_msg.role == "assistant"
        assert asst_msg.content == "Assistant persisted response."


# ---------------------------------------------------------
# Test Requirement 9: Security and Document Ownership
# ---------------------------------------------------------
class TestSecurityAndDocumentOwnership:
    def test_stream_unauthenticated_returns_401(self, setup_db_and_users):
        client = setup_db_and_users["client"]
        res = client.post(
            "/api/v1/conversations/random-conv-id/messages/stream",
            json={"content": "Unauthenticated test"}
        )
        assert res.status_code == 401

    def test_stream_unauthorized_conversation_returns_404(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client = ctx["db"], ctx["client"]
        user_a = ctx["user_a"]
        headers_b = ctx["headers_b"]

        # Create conversation owned by User A
        conv_a = Conversation(user_id=user_a.id, title="User A Private Conv")
        db.add(conv_a)
        db.commit()
        db.refresh(conv_a)

        # User B attempts to access User A's conversation
        res = client.post(
            f"/api/v1/conversations/{conv_a.id}/messages/stream",
            headers=headers_b,
            json={"content": "Unauthorized message attempt"}
        )
        assert res.status_code == 404

    def test_query_stream_unauthorized_document_returns_403(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client = ctx["db"], ctx["client"]
        user_a = ctx["user_a"]
        headers_b = ctx["headers_b"]

        doc_a = _create_test_document(db, user_a.id, "User A Secret Document", name="Secret A")

        # User B attempts to query User A's document
        res = client.post(
            "/api/v1/query/stream",
            headers=headers_b,
            json={"query": "Read secret", "document_ids": [doc_a.id]}
        )
        assert res.status_code == 403
        assert "unauthorized" in res.json()["detail"].lower()


# ---------------------------------------------------------
# Test Requirement 10: Non-streaming Regression
# ---------------------------------------------------------
class TestNonStreamingRegression:
    def test_non_streaming_conversation_message_works(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        user = ctx["user_a"]

        conv = Conversation(user_id=user.id, title="Regression Non-Stream")
        db.add(conv)
        db.commit()
        db.refresh(conv)

        doc = _create_test_document(db, user.id, "Content for regression check.")

        with patch("app.api.v1.endpoints.conversations.ai_provider.generate", new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = "Non-streaming answer for regression test."
            res = client.post(
                f"/api/v1/conversations/{conv.id}/messages",
                headers=headers,
                json={"content": "Non-streaming query"}
            )
            assert res.status_code == 200
            data = res.json()
            assert data["status"] == "SUPPORTED"
            assert data["answer"] == "Non-streaming answer for regression test."

    def test_non_streaming_query_works(self, setup_db_and_users):
        ctx = setup_db_and_users
        db, client, headers = ctx["db"], ctx["client"], ctx["headers_a"]
        doc = _create_test_document(db, ctx["user_a"].id, "Regression query content.")

        with patch("app.api.v1.endpoints.query.ai_provider.generate", new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = "Non-streaming query answer response."
            res = client.post(
                "/api/v1/query/",
                headers=headers,
                json={"query": "Test query non-streaming", "document_ids": [doc.id]}
            )
            assert res.status_code == 200
            data = res.json()
            assert data["status"] == "SUPPORTED"
            assert data["answer"] == "Non-streaming query answer response."
