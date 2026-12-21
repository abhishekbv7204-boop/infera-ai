import os
import io
import json
import zipfile
import tempfile
import pymupdf as fitz
import pytest
from unittest.mock import AsyncMock, patch

from app.processing.extractors import get_extractor_for_mime_type, PDFExtractor, DocxExtractor, ExcelExtractor, ImageExtractor, TextExtractor
from app.services.universal_document_analysis_service import UniversalDocumentAnalysisService
from app.schemas.ocr_schemas import StandardizedOCRResponse


def _write_temp(suffix: str, data: bytes) -> str:
    fd, path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    with open(path, "wb") as f:
        f.write(data)
    return path


def test_text_markdown_html_json_csv_tsv_extractors():
    paths = []
    try:
        # 1. TXT (UTF-16)
        p_txt = _write_temp(".txt", "Long document alpha section.".encode("utf-16"))
        paths.append(p_txt)
        res = get_extractor_for_mime_type("text/plain", p_txt).extract(p_txt)
        assert "Long document alpha section." in res[0]["text"]

        # 2. HTML
        p_html = _write_temp(".html", b"<html><script>bad()</script><body><h1>Title</h1><p>Contract clause 1</p></body></html>")
        paths.append(p_html)
        res_html = get_extractor_for_mime_type("text/html", p_html).extract(p_html)
        assert "Contract clause 1" in res_html[0]["text"]
        assert "bad()" not in res_html[0]["text"]

        # 3. JSON
        p_json = _write_temp(".json", json.dumps({"invoice": "INV-99", "total": 450}).encode("utf-8"))
        paths.append(p_json)
        res_json = get_extractor_for_mime_type("application/json", p_json).extract(p_json)
        assert "INV-99" in res_json[0]["text"]

        # 4. CSV & TSV
        p_csv = _write_temp(".csv", b"Item,Qty,Price\nAmoxicillin,10,50\n")
        p_tsv = _write_temp(".tsv", b"Drug\tDose\nMetformin\t500mg\n")
        paths.extend([p_csv, p_tsv])
        assert "Amoxicillin | 10 | 50" in get_extractor_for_mime_type("text/csv", p_csv).extract(p_csv)[0]["text"]
        assert "Metformin | 500mg" in get_extractor_for_mime_type("text/tab-separated-values", p_tsv).extract(p_tsv)[0]["text"]
    finally:
        for p in paths:
            if os.path.exists(p):
                os.remove(p)


def test_doc_rtf_docx_and_xls_xlsx_extractors():
    paths = []
    try:
        # 1. RTF (both nested header group and flat single-brace RTF)
        p_rtf = _write_temp(".rtf", br"{\rtf1\ansi {\fonttbl\f0 Arial;} Hello clinical report.\par Next line here.}")
        p_rtf_flat = _write_temp(".rtf", br"{\rtf1\ansi Flat clinical follow-up note.\par}")
        paths.extend([p_rtf, p_rtf_flat])
        assert "Hello clinical report." in DocxExtractor().extract(p_rtf)[0]["text"]
        assert "Flat clinical follow-up note." in DocxExtractor().extract(p_rtf_flat)[0]["text"]

        # 2. Legacy binary OLE2 .doc simulation
        ole_payload = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 16 + "Patient summary report 2026 verified".encode("utf-16-le")
        p_doc = _write_temp(".doc", ole_payload)
        paths.append(p_doc)
        doc_res = get_extractor_for_mime_type("application/msword", p_doc).extract(p_doc)
        assert "Patient summary report 2026 verified" in doc_res[0]["text"]

        # 3. Real DOCX
        import docx
        d = docx.Document()
        d.add_heading("Project Architecture", level=1)
        d.add_paragraph("Detailed system specification across 30 modules.")
        p_docx = _write_temp(".docx", b"")
        paths.append(p_docx)
        d.save(p_docx)
        assert "Detailed system specification" in DocxExtractor().extract(p_docx)[0]["text"]

        # 4. Real XLSX
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Metrics"
        ws.append(["Metric", "Value"])
        ws.append(["Accuracy", "98.5%"])
        p_xlsx = _write_temp(".xlsx", b"")
        paths.append(p_xlsx)
        wb.save(p_xlsx)
        xlsx_res = ExcelExtractor().extract(p_xlsx)
        assert "Accuracy | 98.5%" in xlsx_res[0]["text"]

        # 5. Legacy HTML-exported .xls
        p_xls = _write_temp(".xls", b"<html><table><tr><th>Code</th><th>Amount</th></tr><tr><td>A1</td><td>500</td></tr></table></html>")
        paths.append(p_xls)
        xls_res = get_extractor_for_mime_type("application/vnd.ms-excel", p_xls).extract(p_xls)
        assert "500" in xls_res[0]["text"]
    finally:
        for p in paths:
            if os.path.exists(p):
                os.remove(p)


def test_pdf_native_and_scanned_offline_router():
    paths = []
    try:
        # Native digital multi-page PDF
        pdf = fitz.open()
        for idx in range(3):
            pg = pdf.new_page()
            pg.insert_text((72, 72), f"Page {idx + 1}: Comprehensive enterprise specification content.", fontsize=12)
        p_native = _write_temp(".pdf", pdf.tobytes())
        pdf.close()
        paths.append(p_native)
        native_pages = PDFExtractor().extract(p_native)
        assert len(native_pages) == 3
        assert "Comprehensive enterprise specification content." in native_pages[2]["text"]

        # Scanned PDF (bitmap only) with OCRModelRouter offline fallback
        scanned = fitz.open()
        sp = scanned.new_page()
        pix = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 120, 120), 0)
        sp.insert_image(fitz.Rect(0, 0, sp.rect.width, sp.rect.height), stream=pix.tobytes("png"))
        p_scanned = _write_temp(".pdf", scanned.tobytes())
        scanned.close()
        paths.append(p_scanned)

        mock_resp = StandardizedOCRResponse(
            model_name="paddleocr_pp_ocr_v5",
            document_type="printed_document",
            extracted_text="Scanned page OCR recovered offline",
            confidence=0.94,
            processing_time=0.2,
            status="success",
        )
        with patch("app.ai.ocr_model_router.OCRModelRouter.route_and_execute", new=AsyncMock(return_value=mock_resp)):
            sc_pages = PDFExtractor().extract(p_scanned)
        assert len(sc_pages) == 1
        assert "Scanned page OCR recovered offline" in sc_pages[0]["text"]
    finally:
        for p in paths:
            if os.path.exists(p):
                os.remove(p)


def test_long_document_context_sampling_covers_start_middle_end():
    long_text = ("START_MARKER " * 500) + ("MIDDLE_MARKER " * 500) + ("END_MARKER " * 500)
    sampled = UniversalDocumentAnalysisService._build_long_document_context(long_text, max_chars=9000)
    assert len(sampled) <= 9200
    assert "START_MARKER" in sampled
    assert "MIDDLE_MARKER" in sampled
    assert "END_MARKER" in sampled


def test_parse_json_object_unwraps_ollama_schema_echo():
    from app.ai.provider import _parse_json_object

    wrapped = json.dumps({
        "type": "object",
        "properties": {
            "entities": [{"name": "Transformer", "type": "CONCEPT"}],
            "relationships": [{"source": "Transformer", "target": "Self-Attention", "type": "USES"}],
        },
    })
    parsed = _parse_json_object(wrapped)
    assert isinstance(parsed, dict)
    assert "entities" in parsed
    assert parsed["entities"][0]["name"] == "Transformer"


def test_knowledge_extractor_large_notes_entities_and_relationships():
    import asyncio
    from app.knowledge.extractor import KnowledgeExtractor

    ke = KnowledgeExtractor()
    intro = (
        "# 1. Distributed Systems Fundamentals\n"
        "Consensus Protocol: Coordinates state replication across independent compute nodes.\n"
        "Raft Algorithm depends on Leader Election and Log Replication.\n"
    )
    filler = ("System throughput scales horizontally with partitioned storage nodes.\n" * 240)
    middle = (
        "\n## 2. Database Indexing & B-Tree Internals\n"
        "Write-Ahead Log guarantees durability before page flushes.\n"
        "Query Planner contains Cost Optimizer for join ordering.\n"
    )
    tail = (
        "\n## 3. Caching & Eviction Policies\n"
        "Redis Cluster uses consistent hashing for shard routing.\n"
    )
    large_notes = intro + filler + middle + filler + tail
    assert len(large_notes) > 15000

    with patch.object(ke.ai_provider, "generate_structured", new=AsyncMock(return_value={})):
        entities = asyncio.run(ke.extract_entities(large_notes))
        assert len(entities) >= 4
        names = {e["name"] for e in entities}
        assert any("Distributed Systems Fundamentals" in n or "Consensus Protocol" in n for n in names)

        rels = asyncio.run(ke.extract_relationships(large_notes, entities))
        assert len(rels) >= 1
        assert all({"source_entity", "target_entity", "relationship_type"} <= set(r.keys()) for r in rels)


def test_topic_extractor_parses_markdown_chaptered_and_multipage_notes():
    from app.services.topic_extractor import TopicExtractor

    md_pages = [
        "# Machine Learning Basics\nSupervised Learning: Uses labeled datasets.\n## 1.2 Gradient Descent\nOptimizes loss.",
        "## 2.1 Neural Networks\nBackpropagation computes gradients.\n### 2.2 Regularization\nPrevents overfitting.",
    ]
    md_topics = TopicExtractor._parse_document_structure(md_pages)
    assert len(md_topics) >= 3
    titles = [t["title"] for t in md_topics]
    assert any("Machine Learning Basics" in t for t in titles)
    assert any("Gradient Descent" in t for t in titles)

    # Unformatted multi-page prose without explicit headings should still yield per-section topics
    plain_pages = [f"Page {i} discussion of distributed consensus protocols and state machines." for i in range(1, 7)]
    plain_topics = TopicExtractor._parse_document_structure(plain_pages)
    assert len(plain_topics) >= 2


def test_compare_endpoint_supports_three_documents_with_shared_topics():
    import uuid
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.database import SessionLocal, Base, engine
    from app.models.domain import User, Document, DocumentStatus, DocumentTopic, Entity
    from app.core.security import get_password_hash, create_access_token
    from app.api.v1.endpoints import compare as compare_ep

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    created_doc_ids = []
    user = None
    try:
        user = User(
            email=f"compare3_{uuid.uuid4().hex[:6]}@infera-ai.com",
            name="Compare Tester",
            hashed_password=get_password_hash("pass123!"),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token({"sub": user.id})

        doc_specs = [
            ("Cloud Notes Q1.pdf", ["Kubernetes", "Service Mesh", "Observability"], "Service Mesh handles mTLS."),
            ("Architecture Notes Q2.pdf", ["Kubernetes", "Observability", "GraphQL"], "GraphQL federation patterns."),
            ("Platform Spec Q3.pdf", ["Kubernetes", "Observability", "Zero Trust"], "Zero Trust policy engine."),
        ]
        for fname, topics, ent_name in doc_specs:
            doc = Document(
                user_id=user.id,
                name=fname,
                file_name=fname.lower().replace(" ", "_"),
                mime_type="application/pdf",
                file_size=1024,
                storage_path=f"uploads/{uuid.uuid4().hex}.pdf",
                status=DocumentStatus.READY,
                document_type="technical_notes",
                page_count=4,
            )
            db.add(doc)
            db.commit()
            db.refresh(doc)
            created_doc_ids.append(doc.id)

            for order_idx, t_title in enumerate(topics, start=1):
                db.add(DocumentTopic(document_id=doc.id, topic_id=f"topic_{order_idx:03d}", title=t_title, module="Core", order=order_idx))
            db.add(Entity(document_id=doc.id, name=ent_name, type="CONCEPT"))
            db.commit()

        client = TestClient(app)
        kg_resp = client.get(
            f"/api/v1/documents/{created_doc_ids[0]}/knowledge",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert kg_resp.status_code == 200
        kg_body = kg_resp.json()
        assert kg_body["success"] is True
        assert len(kg_body["data"]["topics"]) == 3
        assert kg_body["data"]["topics"][0]["title"] == "Kubernetes"

        with patch.object(compare_ep.ai_provider, "generate_structured", new=AsyncMock(return_value={})):
            resp = client.post(
                "/api/v1/compare/",
                json={"document_ids": created_doc_ids},
                headers={"Authorization": f"Bearer {token}"},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["success"] is True
        assert body["meta"]["compared_count"] == 3
        data = body["data"]
        assert len(data["compared_documents"]) == 3
        shared_lower = {s.lower() for s in data["shared_topics"]}
        assert "kubernetes" in shared_lower
        assert "observability" in shared_lower
        assert len(data["similarities"]) >= 1
        assert len(data["differences"]) >= 1
    finally:
        for did in created_doc_ids:
            db.query(DocumentTopic).filter(DocumentTopic.document_id == did).delete()
            db.query(Entity).filter(Entity.document_id == did).delete()
            db.query(Document).filter(Document.id == did).delete()
        if user is not None:
            db.query(User).filter(User.id == user.id).delete()
        db.commit()
        db.close()


def test_gemini_vision_parses_box2d_bounding_boxes():
    import asyncio
    from unittest.mock import MagicMock
    from app.services.gemini_vision_service import GeminiVisionService

    svc = GeminiVisionService(api_key="AIzaDummyKeyForUnitTest123456")
    fake_resp = MagicMock()
    fake_resp.text = json.dumps({
        "full_transcription": "Rx\nAmoxicillin 500mg TID",
        "confidence_assessment": 0.94,
        "regions": [
            {
                "text": "Rx",
                "region_type": "header",
                "box_2d": [100, 50, 200, 150],
                "confidence": 0.98,
                "page_number": 1,
            },
            {
                "text": "Amoxicillin 500mg TID",
                "region_type": "medication",
                "box_2d": [260, 80, 340, 880],
                "confidence": 0.92,
                "page_number": 1,
            },
        ],
    })
    with patch("app.services.gemini_vision_service.genai.GenerativeModel") as mock_gm:
        mock_gm.return_value.generate_content.return_value = fake_resp
        out = asyncio.run(svc.analyze_document(b"\x89PNG\r\n\x1a\nfake", document_type="medical_prescription"))

    assert out.status == "success"
    assert len(out.regions) == 2
    assert out.regions[0].bounding_box == [0.05, 0.1, 0.1, 0.1]
    assert out.regions[1].bounding_box == [0.08, 0.26, 0.8, 0.08]


def test_image_spatial_bounding_boxes_opencv_fallback_for_zero_boxes():
    from PIL import Image, ImageDraw
    from app.services.ocr_service import OCRSpatialService

    img = Image.new("RGB", (600, 300), "white")
    draw = ImageDraw.Draw(img)
    draw.text((40, 40), "Line 1: Handwritten Note Heading", fill="black")
    draw.text((40, 130), "Line 2: Tab. Azithromycin 500mg OD", fill="black")
    draw.text((40, 210), "Line 3: Review after 5 days", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    img_path = _write_temp(".png", buf.getvalue())

    try:
        zero_box_regions = [
            {"text": "Line 1: Handwritten Note Heading", "region_type": "heading", "bounding_box": [0, 0, 0, 0]},
            {"text": "Line 2: Tab. Azithromycin 500mg OD", "region_type": "medication", "bounding_box": [0, 0, 0, 0]},
            {"text": "Line 3: Review after 5 days", "region_type": "text", "bounding_box": [0, 0, 0, 0]},
        ]
        built = OCRSpatialService.build_spatial_regions_for_image(
            image_path=img_path,
            extracted_text="Line 1\nLine 2\nLine 3",
            raw_regions=zero_box_regions,
            document_id="doc-img-test",
            width=600,
            height=300,
        )
        assert len(built) == 3
        for reg in built:
            assert reg["width"] >= 0.02
            assert reg["height"] >= 0.01
            assert not (reg["x"] == 0.0 and reg["y"] == 0.0 and reg["width"] <= 0.015)

        empty_built = OCRSpatialService.build_spatial_regions_for_image(
            image_path=img_path,
            extracted_text="Line 1: Handwritten Note Heading\nLine 2: Tab. Azithromycin 500mg OD",
            raw_regions=[],
            document_id="doc-img-empty",
            width=600,
            height=300,
        )
        assert len(empty_built) == 2
        assert all(r["width"] >= 0.02 and r["height"] >= 0.01 for r in empty_built)
    finally:
        if os.path.exists(img_path):
            os.remove(img_path)


def test_removed_study_routes_disabled():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)
    assert client.post("/api/v1/viva/start", json={}).status_code == 404
    assert client.get("/api/v1/cheatsheet/list").status_code == 404
    assert client.get("/api/v1/learning/sessions").status_code == 404
