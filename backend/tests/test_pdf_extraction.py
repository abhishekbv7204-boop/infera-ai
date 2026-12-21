import time
import pytest
import pymupdf
from app.processing.extractors import PDFExtractor


def _make_text_pdf(pages):
    doc = pymupdf.open()
    for page_text in pages:
        pg = doc.new_page()
        pg.insert_text((72, 72), page_text, fontsize=12)
    return doc.tobytes()


def _make_encrypted_pdf(password="secret"):
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((72, 72), "Secret content.", fontsize=12)
    return doc.tobytes(
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        owner_pw=password,
        user_pw=password,
        permissions=-1,
    )


def _make_valid_png_1x1_white() -> bytes:
    """Build a valid 1x1 white RGB PNG using only stdlib (zlib + struct)."""
    import struct, zlib
    def _chunk(tag: bytes, data: bytes) -> bytes:
        c = struct.pack('>I', len(data)) + tag + data
        return c + struct.pack('>I', zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)  # 1x1, 8-bit RGB
    raw  = b'\x00\xFF\xFF\xFF'                             # filter=None, RGB white
    idat = zlib.compress(raw)
    png  = b'\x89PNG\r\n\x1a\n'
    png += _chunk(b'IHDR', ihdr)
    png += _chunk(b'IDAT', idat)
    png += _chunk(b'IEND', b'')
    return png


def _make_image_only_pdf() -> bytes:
    """PDF whose only page has a raster image and zero native text."""
    doc = pymupdf.open()
    pg  = doc.new_page()
    png = _make_valid_png_1x1_white()
    pg.insert_image(pymupdf.Rect(0, 0, pg.rect.width, pg.rect.height), stream=png)
    return doc.tobytes()


def _make_empty_pdf() -> bytes:
    """
    Return a minimal but structurally valid PDF that has 0 pages.
    PyMuPDF >= 1.28 refuses to *serialize* a 0-page document, so we craft
    the bytes directly.  This is still a valid PDF that fitz.open() can read.
    """
    # Absolute-minimum PDF with an empty /Pages tree (page_count == 0).
    body = (
        b"%PDF-1.4\n"
        b"1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\n"
        b"xref\n0 3\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"trailer<</Size 3/Root 1 0 R>>\n"
        b"startxref\n107\n"
        b"%%EOF\n"
    )
    return body


@pytest.fixture()
def tmp_pdf(tmp_path):
    def _write(name, data):
        p = tmp_path / name
        p.write_bytes(data)
        return str(p)
    return _write


class TestValidTextPDF:
    CONTENT = "The quick brown fox jumps over the lazy dog."

    def test_returns_page_list(self, tmp_pdf):
        path = tmp_pdf("s.pdf", _make_text_pdf([self.CONTENT]))
        pages = PDFExtractor().extract(path)
        assert isinstance(pages, list) and len(pages) == 1

    def test_page_number_is_one_based(self, tmp_pdf):
        path = tmp_pdf("s2.pdf", _make_text_pdf([self.CONTENT]))
        assert PDFExtractor().extract(path)[0]["page_number"] == 1

    def test_extracted_text_is_real_content(self, tmp_pdf):
        path = tmp_pdf("real.pdf", _make_text_pdf([self.CONTENT]))
        text = PDFExtractor().extract(path)[0]["text"]
        assert "fox" in text or "quick" in text, f"Not real content: {text!r}"
        assert "Simulated" not in text

    def test_metadata_contains_dimensions(self, tmp_pdf):
        path = tmp_pdf("dims.pdf", _make_text_pdf([self.CONTENT]))
        meta = PDFExtractor().extract(path)[0]["metadata"]
        assert meta["width"] > 0 and meta["height"] > 0


class TestMultiPagePDF:
    PAGES = ["Page one AI overview.", "Page two ML fundamentals.", "Page three deep learning."]

    def test_correct_page_count(self, tmp_pdf):
        assert len(PDFExtractor().extract(tmp_pdf("mp.pdf", _make_text_pdf(self.PAGES)))) == 3

    def test_page_numbers_sequential(self, tmp_pdf):
        pages = PDFExtractor().extract(tmp_pdf("mp2.pdf", _make_text_pdf(self.PAGES)))
        assert [p["page_number"] for p in pages] == [1, 2, 3]

    def test_page_boundaries_preserved(self, tmp_pdf):
        pages = PDFExtractor().extract(tmp_pdf("mp3.pdf", _make_text_pdf(self.PAGES)))
        assert "AI" in pages[0]["text"] or "overview" in pages[0]["text"]
        assert "deep" in pages[2]["text"] or "learning" in pages[2]["text"]
        assert "AI" not in pages[2]["text"]


class TestEmptyPDF:
    def test_raises_value_error(self, tmp_pdf):
        path = tmp_pdf("empty.pdf", _make_empty_pdf())
        with pytest.raises(ValueError, match="empty"):
            PDFExtractor().extract(path)


class TestCorruptedPDF:
    def test_bad_magic_bytes_raises(self, tmp_pdf):
        path = tmp_pdf("corrupt.pdf", b"not a real pdf content here")
        with pytest.raises(ValueError):
            PDFExtractor().extract(path)

    def test_nonexistent_file_raises(self):
        with pytest.raises(ValueError, match="Cannot read file"):
            PDFExtractor().extract("/nonexistent/path/to/file.pdf")


class TestPasswordProtectedPDF:
    def test_raises_value_error(self, tmp_pdf):
        path = tmp_pdf("enc.pdf", _make_encrypted_pdf("s3cr3t"))
        with pytest.raises(ValueError, match="password"):
            PDFExtractor().extract(path)


class TestImageOnlyPDF:
    def test_raises_no_extractable_text(self, tmp_pdf):
        path = tmp_pdf("img.pdf", _make_image_only_pdf())
        with pytest.raises(ValueError, match="no extractable native text"):
            PDFExtractor().extract(path)

    def test_error_message_mentions_ocr(self, tmp_pdf):
        path = tmp_pdf("img2.pdf", _make_image_only_pdf())
        with pytest.raises(ValueError) as exc_info:
            PDFExtractor().extract(path)
        assert "OCR" in str(exc_info.value)


@pytest.fixture(scope="module")
def client_and_db():
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import SessionLocal, engine, Base
    from app.models.domain import User
    from app.core.security import get_password_hash
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    email = "pdf_test_user@example.com"
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, hashed_password=get_password_hash("testpass123"))
        db.add(user)
        db.commit()
    c = TestClient(app)
    token = c.post("/api/v1/auth/login", json={"email": email, "password": "testpass123"}).json()["access_token"]
    yield c, {"Authorization": f"Bearer {token}"}, db
    db.close()


def _wait_status(db, doc_id, target, timeout=60):
    from app.models.domain import Document
    deadline = time.time() + timeout
    while time.time() < deadline:
        db.expire_all()
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc and doc.status == target:
            return doc
        time.sleep(1)
    db.expire_all()
    return db.query(Document).filter(Document.id == doc_id).first()


def _upload(c, h, name, pdf_bytes):
    r = c.post("/api/v1/documents/", headers=h, files={"file": (name, pdf_bytes, "application/pdf")})
    assert r.json()["success"] is True, r.text
    return r.json()["data"]["id"]


P1 = "The mitochondria is the powerhouse of the cell."
P2 = "Photosynthesis converts sunlight into chemical energy."


class TestPipelineIntegration:
    def test_valid_pdf_reaches_ready(self, client_and_db):
        from app.models.domain import DocumentStatus
        c, h, db = client_and_db
        did = _upload(c, h, "bio.pdf", _make_text_pdf([P1, P2]))
        doc = _wait_status(db, did, DocumentStatus.READY)
        assert doc.status == DocumentStatus.READY

    def test_chunks_created(self, client_and_db):
        from app.models.domain import DocumentStatus, DocumentChunk
        c, h, db = client_and_db
        did = _upload(c, h, "bio2.pdf", _make_text_pdf([P1, P2]))
        _wait_status(db, did, DocumentStatus.READY)
        db.expire_all()
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == did).all()
        assert len(chunks) > 0

    def test_embeddings_generated(self, client_and_db):
        from app.models.domain import DocumentStatus, DocumentChunk
        c, h, db = client_and_db
        did = _upload(c, h, "emb.pdf", _make_text_pdf([P1]))
        _wait_status(db, did, DocumentStatus.READY)
        db.expire_all()
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == did).all()
        assert all(ch.embedding is not None for ch in chunks)

    def test_page_id_populated(self, client_and_db):
        from app.models.domain import DocumentStatus, DocumentChunk
        c, h, db = client_and_db
        did = _upload(c, h, "pg.pdf", _make_text_pdf([P1, P2]))
        _wait_status(db, did, DocumentStatus.READY)
        db.expire_all()
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == did).all()
        null_pg = [ch for ch in chunks if ch.page_id is None]
        assert null_pg == [], f"{len(null_pg)} chunk(s) have page_id=None"

    def test_corrupted_pdf_reaches_failed(self, client_and_db):
        from app.models.domain import DocumentStatus
        c, h, db = client_and_db
        r = c.post("/api/v1/documents/", headers=h, files={"file": ("bad.pdf", b"not a real pdf", "application/pdf")})
        assert r.json()["success"] is True
        doc = _wait_status(db, r.json()["data"]["id"], DocumentStatus.FAILED, timeout=30)
        assert doc.status == DocumentStatus.FAILED


class TestPageCitations:
    C1 = "The speed of light is approximately 299792458 metres per second."
    C2 = "Einstein proposed general relativity in 1915."

    def test_citations_have_page_number(self, client_and_db):
        from app.models.domain import DocumentStatus
        c, h, db = client_and_db
        did = _upload(c, h, "phys.pdf", _make_text_pdf([self.C1, self.C2]))
        _wait_status(db, did, DocumentStatus.READY)
        qr = c.post("/api/v1/query/", headers=h, json={"query": "What is the speed of light?", "document_ids": [did]})
        assert qr.status_code == 200
        ev = qr.json().get("evidence", [])
        assert len(ev) > 0, "No evidence returned"
        pages_found = [e["page"] for e in ev if e.get("page") is not None]
        assert len(pages_found) > 0, "All citations have page=None"
