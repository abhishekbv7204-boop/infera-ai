import os
import json
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import User, Document, DocumentPage, DocumentChunk, Conversation, ChunkType, DocumentStatus
from app.core.security import get_password_hash
from app.processing.chunking import structured_chunk_text, semantic_chunk_text, ChunkType
from app.retrieval.engine import HybridRetrievalEngine
from app.api.v1.endpoints.query import calculate_rag_status


# ---------------------------------------------------------
# Fixtures
# ---------------------------------------------------------

@pytest.fixture(scope="module")
def setup_phase2_users():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # User 1
    user1 = db.query(User).filter(User.email == "p2_user1@example.com").first()
    if not user1:
        user1 = User(
            email="p2_user1@example.com",
            hashed_password=get_password_hash("pass123"),
            name="Phase 2 User One"
        )
        db.add(user1)
        db.commit()
        db.refresh(user1)

    # User 2
    user2 = db.query(User).filter(User.email == "p2_user2@example.com").first()
    if not user2:
        user2 = User(
            email="p2_user2@example.com",
            hashed_password=get_password_hash("pass123"),
            name="Phase 2 User Two"
        )
        db.add(user2)
        db.commit()
        db.refresh(user2)

    client = TestClient(app)

    token1 = client.post("/api/v1/auth/login", json={"email": "p2_user1@example.com", "password": "pass123"}).json()["access_token"]
    headers1 = {"Authorization": f"Bearer {token1}"}

    token2 = client.post("/api/v1/auth/login", json={"email": "p2_user2@example.com", "password": "pass123"}).json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}

    yield {
        "db": db,
        "client": client,
        "user1": user1,
        "headers1": headers1,
        "user2": user2,
        "headers2": headers2,
    }
    db.close()


def _create_doc_with_chunk(db, user_id: str, title: str, text: str, page_number: int = 1, section: str = "Overview"):
    doc = Document(
        user_id=user_id,
        name=title,
        file_name=f"{title.lower().replace(' ', '_')}.txt",
        mime_type="text/plain",
        file_size=len(text),
        storage_path=f"/fake/{title}.txt",
        status=DocumentStatus.READY
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    page = DocumentPage(
        document_id=doc.id,
        page_number=page_number,
        text=text
    )
    db.add(page)
    db.commit()
    db.refresh(page)

    chunk = DocumentChunk(
        document_id=doc.id,
        page_id=page.id,
        content=text,
        chunk_type=ChunkType.TEXT,
        embedding=[0.08] * 768,
        metadata_={"page_number": page_number, "section": section}
    )
    db.add(chunk)
    db.commit()
    db.refresh(chunk)

    return doc, chunk


# ---------------------------------------------------------
# 1. Answer Status & Hallucination Prevention Tests
# ---------------------------------------------------------

class TestAnswerStatusAndHallucination:
    def test_calculate_rag_status_supported(self):
        evidence = [{"chunk_id": "c1", "content": "Evidence text"}]
        answer = "Infera provides hybrid retrieval with BM25."
        assert calculate_rag_status(answer, evidence) == "SUPPORTED"

    def test_calculate_rag_status_insufficient_when_evidence_empty(self):
        answer = "Some hallucinated answer"
        assert calculate_rag_status(answer, []) == "INSUFFICIENT_EVIDENCE"

    def test_calculate_rag_status_insufficient_on_fallback_phrases(self):
        evidence = [{"chunk_id": "c1", "content": "Evidence text"}]
        phrases = [
            "I couldn't find enough information in the selected documents to answer this confidently.",
            "The document does not contain information about server architecture.",
            "There is no mention of pricing in the provided text.",
            "I am unable to find any details regarding this question.",
            "Information is not provided in the context.",
        ]
        for phrase in phrases:
            assert calculate_rag_status(phrase, evidence) == "INSUFFICIENT_EVIDENCE"

    def test_prevent_hallucination_empty_retrieval(self, setup_phase2_users):
        ctx = setup_phase2_users
        client, headers1 = ctx["client"], ctx["headers1"]

        res = client.post(
            "/api/v1/query/",
            headers=headers1,
            json={"query": "What is the secret recipe?", "document_ids": []}
        )
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "INSUFFICIENT_EVIDENCE"
        assert "couldn't find enough information" in data["answer"].lower()
        assert data["evidence"] == []

    def test_prevent_hallucination_when_llm_admits_no_info(self, setup_phase2_users):
        ctx = setup_phase2_users
        db, client, headers1 = ctx["db"], ctx["client"], ctx["headers1"]
        doc, _ = _create_doc_with_chunk(db, ctx["user1"].id, "Company Policy", "Vacation days are 20 days per year.")

        with patch("app.api.v1.endpoints.query.ai_provider.generate", new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = "The document does not contain details about employee health insurance."
            res = client.post(
                "/api/v1/query/",
                headers=headers1,
                json={"query": "What is health insurance policy?", "document_ids": [doc.id]}
            )
            assert res.status_code == 200
            data = res.json()
            assert data["status"] == "INSUFFICIENT_EVIDENCE"


# ---------------------------------------------------------
# 2. Improved Chunking Tests
# ---------------------------------------------------------

class TestImprovedChunking:
    def test_chunking_preserves_table_structure(self):
        sample_doc = """# Financial Overview

| Quarter | Revenue | Profit |
| --- | --- | --- |
| Q1 2026 | $1.2M | $320K |
| Q2 2026 | $1.5M | $410K |

The company demonstrated solid fiscal execution across all regions."""

        chunks = structured_chunk_text(sample_doc)
        table_chunks = [c for c in chunks if c.chunk_type == ChunkType.TABLE]
        assert len(table_chunks) >= 1
        assert "| Quarter | Revenue |" in table_chunks[0].content
        assert "| Q1 2026 | $1.2M |" in table_chunks[0].content

    def test_chunking_preserves_headings_and_sections(self):
        sample_doc = """## Section 1: Authentication Requirements
User passwords must be at least 12 characters and bcrypt hashed.

## Section 2: Storage Architecture
Blob files are stored in object storage with signed tokens."""

        chunks = structured_chunk_text(sample_doc)
        assert len(chunks) == 2
        assert "Authentication Requirements" in chunks[0].section
        assert "Storage Architecture" in chunks[1].section

    def test_chunking_avoids_splitting_sentences(self):
        long_paragraph = (
            "Sentence one describes the primary pipeline execution. "
            "Sentence two explains the vector indexing algorithm. "
            "Sentence three details the background asynchronous queue. "
            "Sentence four confirms the zero data loss guarantee."
        )
        chunks = structured_chunk_text(long_paragraph, max_chunk_size=120, overlap=30)
        assert len(chunks) > 1
        # None of the chunks should end mid-word
        for c in chunks:
            assert not c.content.endswith("pipel")
            assert not c.content.endswith("execut")

    def test_semantic_chunk_text_backward_compatibility(self):
        text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
        result = semantic_chunk_text(text)
        assert isinstance(result, list)
        assert all(isinstance(r, str) for r in result)
        assert len(result) >= 1


# ---------------------------------------------------------
# 3. Hybrid Retrieval Quality Tests
# ---------------------------------------------------------

class TestHybridRetrievalQuality:
    @pytest.mark.asyncio
    async def test_bm25_keyword_boost_exact_term(self, setup_phase2_users):
        ctx = setup_phase2_users
        db, user1 = ctx["db"], ctx["user1"]

        # Create two docs: one matching exact rare keyword, one generic
        doc1, _ = _create_doc_with_chunk(db, user1.id, "Doc Special Code", "Tracking code TX-99482-ALPHA processed successfully.", section="Codes")
        doc2, _ = _create_doc_with_chunk(db, user1.id, "Doc Generic", "General operational report for company management.", section="Reports")

        engine = HybridRetrievalEngine()
        results = await engine.search(
            query="TX-99482-ALPHA",
            db=db,
            document_ids=[doc1.id, doc2.id],
            top_k=2,
            user_id=user1.id
        )

        assert len(results) >= 1
        # Top result must be the exact keyword match
        assert results[0]["document_id"] == doc1.id
        assert "TX-99482-ALPHA" in results[0]["content"]
        assert results[0]["section"] == "Codes"

    @pytest.mark.asyncio
    async def test_retrieval_fallback_when_embedding_fails(self, setup_phase2_users):
        ctx = setup_phase2_users
        db, user1 = ctx["db"], ctx["user1"]

        doc, _ = _create_doc_with_chunk(db, user1.id, "Network Config", "Primary DNS server is 10.0.0.53 with failover.", section="Network")

        engine = HybridRetrievalEngine()
        # Mock embed failure
        with patch.object(engine.ai_provider, "embed", side_effect=RuntimeError("Embedding model offline")):
            results = await engine.search(
                query="Primary DNS server",
                db=db,
                document_ids=[doc.id],
                top_k=1,
                user_id=user1.id
            )
            # Must succeed via keyword BM25 retrieval without crashing
            assert len(results) == 1
            assert "10.0.0.53" in results[0]["content"]


# ---------------------------------------------------------
# 4. Citations Quality Tests
# ---------------------------------------------------------

class TestCitationsQuality:
    def test_query_evidence_includes_page_and_section(self, setup_phase2_users):
        ctx = setup_phase2_users
        db, client, headers1 = ctx["db"], ctx["client"], ctx["headers1"]

        doc, _ = _create_doc_with_chunk(
            db,
            ctx["user1"].id,
            "Security Manual",
            "Multi-factor authentication (MFA) is strictly required for all administrative accounts.",
            page_number=4,
            section="Access Control"
        )

        with patch("app.api.v1.endpoints.query.ai_provider.generate", new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = "MFA is mandatory for admin accounts [Source 1]."
            res = client.post(
                "/api/v1/query/",
                headers=headers1,
                json={"query": "Is MFA required?", "document_ids": [doc.id]}
            )
            assert res.status_code == 200
            data = res.json()
            assert data["status"] == "SUPPORTED"
            assert len(data["evidence"]) > 0
            evidence = data["evidence"][0]

            # Verify complete citation metadata
            assert evidence["document_id"] == doc.id
            assert evidence["document_name"] == "Security Manual"
            assert evidence["page"] == 4
            assert evidence["section"] == "Access Control"
            assert "Multi-factor authentication" in evidence["chunk_content"]


# ---------------------------------------------------------
# 5. Cross-User Document Isolation & Security Tests
# ---------------------------------------------------------

class TestCrossUserIsolation:
    def test_user_cannot_query_other_users_document(self, setup_phase2_users):
        ctx = setup_phase2_users
        db, client = ctx["db"], ctx["client"]
        user1 = ctx["user1"]
        headers2 = ctx["headers2"]  # User 2

        # Create private document for User 1
        doc_u1, _ = _create_doc_with_chunk(
            db, user1.id, "User1 Confidential", "Top secret financial plans for 2027.", section="Confidential"
        )

        # User 2 attempts to query User 1's document
        res = client.post(
            "/api/v1/query/",
            headers=headers2,
            json={"query": "Read secret financial plans", "document_ids": [doc_u1.id]}
        )
        assert res.status_code == 403
        assert "unauthorized" in res.json()["detail"].lower()

    def test_user_cannot_stream_query_other_users_document(self, setup_phase2_users):
        ctx = setup_phase2_users
        db, client = ctx["db"], ctx["client"]
        user1 = ctx["user1"]
        headers2 = ctx["headers2"]

        doc_u1, _ = _create_doc_with_chunk(db, user1.id, "Secret Doc", "Private data.")

        res = client.post(
            "/api/v1/query/stream",
            headers=headers2,
            json={"query": "Private data query", "document_ids": [doc_u1.id]}
        )
        assert res.status_code == 403

    @pytest.mark.asyncio
    async def test_retrieval_engine_enforces_user_id_isolation(self, setup_phase2_users):
        ctx = setup_phase2_users
        db = ctx["db"]
        user1 = ctx["user1"]
        user2 = ctx["user2"]

        doc_u1, _ = _create_doc_with_chunk(db, user1.id, "U1 Secrets", "User 1 secret credentials and tokens.")

        engine = HybridRetrievalEngine()
        # Even if someone directly requests doc_u1.id with User 2's user_id:
        results = await engine.search(
            query="secret credentials",
            db=db,
            document_ids=[doc_u1.id],
            user_id=user2.id
        )
        # Database join filter strictly blocks cross-user data leakage
        assert results == []
