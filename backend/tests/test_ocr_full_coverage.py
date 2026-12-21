import os
import tempfile
import base64
import pytest
import pymupdf as fitz
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import User, Document, DocumentPage, DocumentChunk, DocumentStatus, ChunkType
from app.core.security import get_password_hash
from app.ai.provider import GeminiProvider
from app.processing.extractors import ImageExtractor, PDFExtractor
from app.processing.pipeline import process_document


# ---------------------------------------------------------
# Test Helpers
# ---------------------------------------------------------

def _create_png_bytes(width=60, height=60) -> bytes:
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, width, height), 0)
    return pix.tobytes("png")


def _create_jpg_bytes(width=60, height=60) -> bytes:
    pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, width, height), 0)
    return pix.tobytes("jpg")


def _create_webp_bytes() -> bytes:
    # 1x1 valid WebP binary
    return base64.b64decode("UklGRjIAAABXRUJQVlA4ICYAAACyAgCdASoBAAEALmk0mk0iIiIiIgBoSygABc6zbAAA/v56QAAAAA==")


def _create_native_pdf_bytes(text="Native digital text page.") -> bytes:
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


def _create_mixed_pdf_bytes(page1_text="Chapter 1: Native introduction.", width=80, height=80) -> bytes:
    doc = fitz.open()
    # Page 1: Native digital text
    p1 = doc.new_page()
    p1.insert_text((72, 72), page1_text, fontsize=12)
    # Page 2: Scanned bitmap
    p2 = doc.new_page()
    png_bytes = _create_png_bytes(width, height)
    p2.insert_image(fitz.Rect(0, 0, p2.rect.width, p2.rect.height), stream=png_bytes)
    return doc.tobytes()


@pytest.fixture(scope="module")
def setup_ocr_user_and_client():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    email = "ocr_test_user@example.com"
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            email=email,
            hashed_password=get_password_hash("password123"),
            name="OCR Test User"
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    client = TestClient(app)
    token = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "password123"}
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    yield {"db": db, "client": client, "user": user, "headers": headers}
    db.close()


# ---------------------------------------------------------
# 1. Image OCR Tests (PNG, JPG, WebP)
# ---------------------------------------------------------

class TestImageOCRFormats:
    def test_png_containing_readable_text(self, tmp_path):
        img_path = tmp_path / "diagram.png"
        img_path.write_bytes(_create_png_bytes(100, 50))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="System Architecture: Client -> API Gateway -> Workers"
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            pages = ImageExtractor().extract(str(img_path))
            assert len(pages) == 1
            assert pages[0]["page_number"] == 1
            assert "System Architecture" in pages[0]["text"]
            assert pages[0]["metadata"]["mime_type"] == "image/png"
            assert pages[0]["metadata"]["extraction_method"] == "ocr"

    def test_jpg_containing_readable_text(self, tmp_path):
        img_path = tmp_path / "receipt.jpg"
        img_path.write_bytes(_create_jpg_bytes(120, 80))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Merchant: Coffee Shop\nTotal: $4.50"
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            pages = ImageExtractor().extract(str(img_path))
            assert len(pages) == 1
            assert "Coffee Shop" in pages[0]["text"]
            assert pages[0]["metadata"]["mime_type"] == "image/jpeg"
            assert pages[0]["metadata"]["extraction_method"] == "ocr"

    def test_webp_containing_readable_text(self, tmp_path):
        img_path = tmp_path / "snapshot.webp"
        img_path.write_bytes(_create_webp_bytes())

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Quarterly Revenue Report 2026: +18% Growth"
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            pages = ImageExtractor().extract(str(img_path))
            assert len(pages) == 1
            assert pages[0]["page_number"] == 1
            assert "Quarterly Revenue" in pages[0]["text"]
            assert pages[0]["metadata"]["mime_type"] == "image/webp"
            assert pages[0]["metadata"]["extraction_method"] == "ocr"

    def test_image_with_no_readable_text_raises_error(self, tmp_path):
        img_path = tmp_path / "blank.png"
        img_path.write_bytes(_create_png_bytes(50, 50))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(return_value="")

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            with pytest.raises(ValueError, match="returned no readable text"):
                ImageExtractor().extract(str(img_path))


# ---------------------------------------------------------
# 2. PDF Scenarios: Native, Scanned, and Mixed
# ---------------------------------------------------------

class TestPDFScenarios:
    def test_native_text_pdf_skips_ocr(self, tmp_path):
        pdf_path = tmp_path / "native.pdf"
        pdf_path.write_bytes(_create_native_pdf_bytes("Pure digital documentation."))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock()

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            pages = PDFExtractor().extract(str(pdf_path))
            assert len(pages) == 1
            assert "Pure digital documentation." in pages[0]["text"]
            assert pages[0]["metadata"]["extraction_method"] == "native"
            assert mock_provider.generate_from_image.call_count == 0

    def test_fully_scanned_pdf_triggers_ocr(self, tmp_path):
        pdf_path = tmp_path / "scanned.pdf"
        pdf_path.write_bytes(_create_scanned_pdf_bytes())

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Scanned Invoice #4091 from Vendor"
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            pages = PDFExtractor().extract(str(pdf_path))
            assert len(pages) == 1
            assert pages[0]["page_number"] == 1
            assert "Scanned Invoice #4091" in pages[0]["text"]
            assert pages[0]["metadata"]["extraction_method"] == "ocr"
            assert mock_provider.generate_from_image.call_count == 1

    def test_mixed_native_and_scanned_pdf(self, tmp_path):
        pdf_path = tmp_path / "mixed.pdf"
        pdf_path.write_bytes(_create_mixed_pdf_bytes("Page 1 digital text overview."))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            return_value="Page 2 scanned appendix notes."
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            pages = PDFExtractor().extract(str(pdf_path))
            assert len(pages) == 2
            # Page 1: Native text preserved, no OCR
            assert pages[0]["page_number"] == 1
            assert "Page 1 digital text" in pages[0]["text"]
            assert pages[0]["metadata"]["extraction_method"] == "native"

            # Page 2: Scanned OCR text
            assert pages[1]["page_number"] == 2
            assert "Page 2 scanned appendix" in pages[1]["text"]
            assert pages[1]["metadata"]["extraction_method"] == "ocr"

            # Verify OCR was called only for page 2, not page 1
            assert mock_provider.generate_from_image.call_count == 1

    def test_mixed_pdf_fails_when_scanned_page_ocr_fails(self, tmp_path):
        pdf_path = tmp_path / "mixed_failing.pdf"
        pdf_path.write_bytes(_create_mixed_pdf_bytes("Page 1 digital text overview."))

        mock_provider = AsyncMock()
        mock_provider.generate_from_image = AsyncMock(
            side_effect=RuntimeError("Google Gemini OCR service unavailable")
        )

        with patch("app.processing.extractors.get_ai_provider", return_value=mock_provider):
            with pytest.raises(ValueError, match="OCR extraction failed on page"):
                PDFExtractor().extract(str(pdf_path))


# ---------------------------------------------------------
# 3. Provider Configuration, Timeout, and Quota Handling
# ---------------------------------------------------------

class TestProviderErrorsAndConfig:
    @pytest.mark.asyncio
    async def test_missing_gemini_api_key_raises_configuration_error(self):
        provider = GeminiProvider(api_key="")
        with pytest.raises(ValueError, match="OCR extraction requires a valid Google Gemini API key"):
            await provider.generate_from_image("Extract text", b"test_bytes", "image/png")

    @pytest.mark.asyncio
    async def test_api_timeout_error_handling(self):
        provider = GeminiProvider(api_key="test_key_xyz")
        with patch("google.generativeai.GenerativeModel") as mock_model_cls:
            mock_inst = AsyncMock()
            mock_inst.generate_content_async = AsyncMock(
                side_effect=TimeoutError("Request timed out after 30 seconds")
            )
            mock_model_cls.return_value = mock_inst

            with pytest.raises(ValueError, match="timed out"):
                await provider.generate_from_image("Extract text", b"bytes", "image/png")

    @pytest.mark.asyncio
    async def test_api_quota_error_handling(self):
        provider = GeminiProvider(api_key="test_key_xyz")
        with patch("google.generativeai.GenerativeModel") as mock_model_cls:
            mock_inst = AsyncMock()
            mock_inst.generate_content_async = AsyncMock(
                side_effect=RuntimeError("429 ResourceExhausted: Quota exceeded for model")
            )
            mock_model_cls.return_value = mock_inst

            with pytest.raises(ValueError, match="quota exceeded or rate limit reached"):
                await provider.generate_from_image("Extract text", b"bytes", "image/png")


# ---------------------------------------------------------
# 4. Ingestion Lifecycle: Retry & Multi-File Batch Upload
# ---------------------------------------------------------

class TestIngestionLifecycle:
    @pytest.mark.asyncio
    async def test_retry_failed_document_without_duplicate_chunks(self, setup_ocr_user_and_client, tmp_path):
        ctx = setup_ocr_user_and_client
        db, client, user, headers = ctx["db"], ctx["client"], ctx["user"], ctx["headers"]

        # Create a document in FAILED state with initial dummy page & chunk
        file_path = tmp_path / "retry_doc.pdf"
        file_path.write_bytes(_create_native_pdf_bytes("Initial native text for retry testing."))

        doc = Document(
            user_id=user.id,
            name="retry_doc.pdf",
            file_name="retry_doc.pdf",
            mime_type="application/pdf",
            file_size=len(file_path.read_bytes()),
            storage_path=str(file_path),
            status=DocumentStatus.FAILED,
            error_message="Previous extraction failure"
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)

        # Add initial obsolete chunk
        old_page = DocumentPage(document_id=doc.id, page_number=1, text="Old bad text")
        db.add(old_page)
        db.commit()
        db.refresh(old_page)

        old_chunk = DocumentChunk(
            document_id=doc.id,
            page_id=old_page.id,
            content="Old bad text",
            chunk_type=ChunkType.TEXT
        )
        db.add(old_chunk)
        db.commit()

        # Call retry endpoint
        res = client.post(f"/api/v1/documents/{doc.id}/retry", headers=headers)
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "PROCESSING"

        # Now execute process_document to complete the pipeline
        await process_document(doc.id)

        db.expire_all()
        updated_doc = db.query(Document).filter(Document.id == doc.id).first()
        assert updated_doc.status == DocumentStatus.READY
        assert updated_doc.error_message is None

        # Verify old chunk was replaced and NOT duplicated
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).all()
        assert len(chunks) == 1
        assert "Initial native text" in chunks[0].content
        assert "Old bad text" not in chunks[0].content

    def test_multi_files_batch_upload_images_and_pdfs(self, setup_ocr_user_and_client):
        ctx = setup_ocr_user_and_client
        client, headers = ctx["client"], ctx["headers"]

        png_data = _create_png_bytes(50, 50)
        jpg_data = _create_jpg_bytes(50, 50)
        webp_data = _create_webp_bytes()
        pdf_data = _create_native_pdf_bytes("Batch PDF content.")

        files = [
            ("files", ("image1.png", png_data, "image/png")),
            ("files", ("photo.jpg", jpg_data, "image/jpeg")),
            ("files", ("scan.webp", webp_data, "image/webp")),
            ("files", ("report.pdf", pdf_data, "application/pdf")),
        ]

        with patch("app.api.v1.endpoints.documents.process_document") as mock_process:
            res = client.post(
                "/api/v1/documents/batch",
                headers=headers,
                files=files
            )
            assert res.status_code == 200
            data = res.json()
            assert data["success"] is True
            assert len(data["documents"]) == 4
            assert len(data["errors"]) == 0

            filenames = [d["file_name"] for d in data["documents"]]
            assert "image1.png" in filenames
            assert "photo.jpg" in filenames
            assert "scan.webp" in filenames
            assert "report.pdf" in filenames
