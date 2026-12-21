import pytest
from unittest.mock import AsyncMock, patch
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import User, Document, DocumentPage, DocumentChunk, ChunkType, DocumentStatus
from app.core.security import get_password_hash, create_access_token
from app.agents.infera_agent import InferaAgent, _clean_noise_from_query, _build_fallback_search_queries
from app.agents.tools.youtube_tool import search_youtube_videos
from app.agents.tools.web_tool import search_web_resources



@pytest.fixture(scope="module")
def setup_agent_test_data():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # User A
    user_a = db.query(User).filter(User.email == "agent_user_a@example.com").first()
    if not user_a:
        user_a = User(
            email="agent_user_a@example.com",
            hashed_password=get_password_hash("pass123"),
            name="Agent User A"
        )
        db.add(user_a)
        db.commit()
        db.refresh(user_a)

    # User B (for cross-tenant ownership test)
    user_b = db.query(User).filter(User.email == "agent_user_b@example.com").first()
    if not user_b:
        user_b = User(
            email="agent_user_b@example.com",
            hashed_password=get_password_hash("pass123"),
            name="Agent User B"
        )
        db.add(user_b)
        db.commit()
        db.refresh(user_b)

    # Create document for User A
    doc_a = Document(
        user_id=user_a.id,
        name="Tata Reconnaissance Security Audit.pdf",
        file_name="tata_recon.pdf",
        mime_type="application/pdf",
        file_size=1024,
        storage_path="/fake/tata_recon.pdf",
        status=DocumentStatus.READY
    )
    db.add(doc_a)
    db.commit()
    db.refresh(doc_a)

    page_1 = DocumentPage(
        document_id=doc_a.id,
        page_number=1,
        text="Round 1 - Passive Reconnaissance | Target: tata.com | Date: 30 May 2026. Discovered mail and VPN endpoints."
    )
    db.add(page_1)
    db.commit()
    db.refresh(page_1)

    chunk_1 = DocumentChunk(
        document_id=doc_a.id,
        page_id=page_1.id,
        content="Round 1 - Passive Reconnaissance | Target: tata.com | Date: 30 May 2026 | Subdomains: mail.tata.com, vpn.tata.com. High perimeter exposure.",
        chunk_type=ChunkType.TEXT,
        embedding=[0.05] * 768,
        metadata_={"page_number": 1, "section": "Passive Reconnaissance"}
    )
    db.add(chunk_1)
    db.commit()
    db.refresh(chunk_1)

    # Empty document for zero-evidence test
    doc_empty = Document(
        user_id=user_a.id,
        name="Empty Document.pdf",
        file_name="empty.pdf",
        mime_type="application/pdf",
        file_size=100,
        storage_path="/fake/empty.pdf",
        status=DocumentStatus.READY
    )
    db.add(doc_empty)
    db.commit()
    db.refresh(doc_empty)

    client = TestClient(app)
    token_a = create_access_token(data={"sub": str(user_a.id)})
    headers_a = {"Authorization": f"Bearer {token_a}"}

    token_b = create_access_token(data={"sub": str(user_b.id)})
    headers_b = {"Authorization": f"Bearer {token_b}"}


    yield {
        "db": db,
        "client": client,
        "user_a": user_a,
        "headers_a": headers_a,
        "user_b": user_b,
        "headers_b": headers_b,
        "doc_a": doc_a,
        "chunk_1": chunk_1,
        "doc_empty": doc_empty,
    }
    db.close()



class TestInferaAgentOrchestrator:

    @pytest.mark.asyncio
    async def test_ownership_verification_failure(self, setup_agent_test_data):
        """Verify that accessing another user's document raises HTTPException(404)."""
        data = setup_agent_test_data
        agent = InferaAgent()

        # User B tries to analyze User A's document
        with pytest.raises(HTTPException) as exc_info:
            await agent.analyze_concept(
                db=data["db"],
                user_id=data["user_b"].id,
                document_id=data["doc_a"].id,
                selected_text="Passive Reconnaissance"
            )
        assert exc_info.value.status_code == 404
        assert "not found" in exc_info.value.detail.lower()

    @pytest.mark.asyncio
    async def test_nonexistent_document(self, setup_agent_test_data):
        """Verify that nonexistent document_id raises HTTPException(404)."""
        data = setup_agent_test_data
        agent = InferaAgent()

        with pytest.raises(HTTPException) as exc_info:
            await agent.analyze_concept(
                db=data["db"],
                user_id=data["user_a"].id,
                document_id="00000000-0000-0000-0000-000000000000",
                selected_text="Testing Nonexistent"
            )
        assert exc_info.value.status_code == 404

    @pytest.mark.asyncio
    async def test_successful_concept_analysis_structured_output(self, setup_agent_test_data):
        """Verify successful concept analysis produces all required schema fields."""
        data = setup_agent_test_data
        agent = InferaAgent()

        # Mock AI Provider structured generation
        mock_ai_response = {
            "concept_title": "Passive Reconnaissance Methodology",
            "explanation": "Passive reconnaissance involves gathering external intelligence on tata.com infrastructure without direct intrusive probing.",
            "risk_or_significance": "Exposes mail and VPN gateways which expand the organization attack surface.",
            "attributes": [
                {"key": "Target", "value": "tata.com"},
                {"key": "Action", "value": "Passive Reconnaissance"},
                {"key": "Chronology", "value": "30 May 2026"},
                {"key": "Phase", "value": "Phase 1 - Reconnaissance"}
            ],
            "citations": [
                {"page": 1, "section": "Passive Reconnaissance"}
            ],
            "status": "SUPPORTED",
            "search_queries": [
                "passive reconnaissance perimeter mapping methodology",
                "corporate domain discovery security audit"
            ]
        }

        with patch.object(agent.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_gen:
            mock_gen.return_value = mock_ai_response

            result = await agent.analyze_concept(
                db=data["db"],
                user_id=data["user_a"].id,
                document_id=data["doc_a"].id,
                selected_text="Passive Reconnaissance"
            )

            # Check all required fields are present and valid
            assert "concept_title" in result
            assert isinstance(result["concept_title"], str)
            assert result["concept_title"] == "Passive Reconnaissance Methodology"

            assert "explanation" in result
            assert isinstance(result["explanation"], str)
            assert len(result["explanation"]) > 0

            assert "risk_or_significance" in result
            assert isinstance(result["risk_or_significance"], str)

            assert "attributes" in result
            assert isinstance(result["attributes"], list)
            assert len(result["attributes"]) > 0
            for attr in result["attributes"]:
                assert "key" in attr and "value" in attr

            assert "citations" in result
            assert isinstance(result["citations"], list)
            assert len(result["citations"]) > 0
            for cit in result["citations"]:
                assert "page" in cit and isinstance(cit["page"], int)
                assert "section" in cit and isinstance(cit["section"], str)

            assert result["status"] in {"SUPPORTED", "PARTIALLY_SUPPORTED", "INSUFFICIENT_EVIDENCE"}
            assert result["status"] == "SUPPORTED"

            assert "search_queries" in result
            assert isinstance(result["search_queries"], list)
            assert len(result["search_queries"]) == 2

    @pytest.mark.asyncio
    async def test_chunk_id_prioritization(self, setup_agent_test_data):
        """Verify that passing a specific chunk_id prioritizes that chunk in citations."""
        data = setup_agent_test_data
        agent = InferaAgent()

        with patch.object(agent.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_gen:
            mock_gen.side_effect = Exception("LLM unavailable")

            result = await agent.analyze_concept(
                db=data["db"],
                user_id=data["user_a"].id,
                document_id=data["doc_a"].id,
                selected_text="Target: tata.com",
                chunk_id=data["chunk_1"].id
            )

            assert result["status"] == "SUPPORTED"
            assert any(c["page"] == 1 for c in result["citations"])
            assert any(c["section"] == "Passive Reconnaissance" for c in result["citations"])

    @pytest.mark.asyncio
    async def test_zero_evidence_edge_case(self, setup_agent_test_data):
        """Verify handling when document has no matching evidence."""
        data = setup_agent_test_data
        agent = InferaAgent()

        result = await agent.analyze_concept(
            db=data["db"],
            user_id=data["user_a"].id,
            document_id=data["doc_empty"].id,
            selected_text="Quantum Cryptography Teleportation"
        )

        assert result["status"] == "INSUFFICIENT_EVIDENCE"
        assert result["citations"] == []
        assert "insufficient evidence" in result["explanation"].lower()
        assert len(result["search_queries"]) == 2

    @pytest.mark.asyncio
    async def test_ai_fallback_handling(self, setup_agent_test_data):
        """Verify deterministic grounded fallback when AI provider throws an error."""
        data = setup_agent_test_data
        agent = InferaAgent()

        with patch.object(agent.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_gen:
            mock_gen.side_effect = RuntimeError("API key quota exceeded")

            result = await agent.analyze_concept(
                db=data["db"],
                user_id=data["user_a"].id,
                document_id=data["doc_a"].id,
                selected_text="Critical vulnerability in VPN gateway"
            )

            # Grounded fallback must still conform to schema
            assert isinstance(result["concept_title"], str)
            assert len(result["concept_title"]) > 0
            assert isinstance(result["explanation"], str)
            assert "Infera" in result["explanation"]
            assert isinstance(result["risk_or_significance"], str)
            assert isinstance(result["attributes"], list)
            assert len(result["attributes"]) > 0
            assert isinstance(result["citations"], list)
            assert len(result["search_queries"]) == 2

    def test_noise_cleaning_from_queries(self):
        """Verify that document dates, file names, and internal prefixes are stripped."""
        dirty_input = "Round 1 - Passive Reconnaissance | Target: tata.com | Date: 30 May 2026 | audit_report.pdf"
        cleaned = _clean_noise_from_query(dirty_input)
        assert "30 May 2026" not in cleaned
        assert "audit_report.pdf" not in cleaned
        assert "Round 1 -" not in cleaned
        assert "Target:" not in cleaned
        assert "tata.com" in cleaned

        queries = _build_fallback_search_queries(dirty_input)
        assert len(queries) == 2
        for q in queries:
            assert "30 May 2026" not in q
            assert ".pdf" not in q


class TestExploreConceptEndpointAndTools:

    def test_explore_concept_unauthenticated(self, setup_agent_test_data):
        """Unauthenticated requests must be rejected with 401."""
        data = setup_agent_test_data
        client = data["client"]
        doc_id = data["doc_a"].id

        resp = client.post(
            f"/api/v1/documents/{doc_id}/explore-concept",
            json={"selected_text": "Passive Reconnaissance"}
        )
        assert resp.status_code in {401, 403}

    def test_explore_concept_cross_user_security(self, setup_agent_test_data):
        """User B cannot explore a concept in User A's document."""
        data = setup_agent_test_data
        client = data["client"]
        doc_a_id = data["doc_a"].id
        headers_b = data["headers_b"]

        resp = client.post(
            f"/api/v1/documents/{doc_a_id}/explore-concept",
            headers=headers_b,
            json={"selected_text": "Passive Reconnaissance"}
        )
        assert resp.status_code == 404
        assert "not found" in resp.json().get("detail", "").lower()

    def test_explore_concept_endpoint_success(self, setup_agent_test_data):
        """Authenticated user successfully explores concept and gets unified synthesis with recommendations."""
        data = setup_agent_test_data
        client = data["client"]
        doc_a_id = data["doc_a"].id
        chunk_1_id = data["chunk_1"].id
        headers_a = data["headers_a"]

        mock_yt_results = [
            {
                "title": "Passive Reconnaissance Walkthrough",
                "channel": "CyberSec Pro",
                "duration": "14:20",
                "thumbnail": "https://img.youtube.com/vi/test123/hqdefault.jpg",
                "url": "https://www.youtube.com/watch?v=test123"
            }
        ]
        mock_web_results = [
            {
                "title": "Passive Reconnaissance Guide",
                "domain": "owasp.org",
                "snippet": "Detailed overview of passive intelligence gathering and OSINT.",
                "url": "https://owasp.org/www-project-web-security-testing-guide/"
            }
        ]

        with patch("app.api.v1.endpoints.documents.search_youtube_videos", new_callable=AsyncMock) as mock_yt, \
             patch("app.api.v1.endpoints.documents.search_web_resources", new_callable=AsyncMock) as mock_web:
            mock_yt.return_value = mock_yt_results
            mock_web.return_value = mock_web_results

            resp = client.post(
                f"/api/v1/documents/{doc_a_id}/explore-concept",
                headers=headers_a,
                json={
                    "selected_text": "Round 1 - Passive Reconnaissance | Target: tata.com",
                    "chunk_id": chunk_1_id
                }
            )

            assert resp.status_code == 200
            body = resp.json()

            assert "concept_title" in body
            assert "explanation" in body
            assert "risk_or_significance" in body
            assert "attributes" in body
            assert "citations" in body
            assert "status" in body
            assert "youtube_recommendations" in body
            assert "web_resources" in body

            assert len(body["youtube_recommendations"]) == 1
            assert body["youtube_recommendations"][0]["title"] == "Passive Reconnaissance Walkthrough"

            assert len(body["web_resources"]) == 1
            assert body["web_resources"][0]["domain"] == "owasp.org"

    def test_explore_concept_tool_fallbacks(self, setup_agent_test_data):
        """Endpoint handles external discovery tool failures gracefully without crashing."""
        data = setup_agent_test_data
        client = data["client"]
        doc_a_id = data["doc_a"].id
        headers_a = data["headers_a"]

        with patch("app.api.v1.endpoints.documents.search_youtube_videos", new_callable=AsyncMock) as mock_yt, \
             patch("app.api.v1.endpoints.documents.search_web_resources", new_callable=AsyncMock) as mock_web:
            mock_yt.side_effect = RuntimeError("YouTube network timeout")
            mock_web.side_effect = ConnectionError("Web search connection reset")

            resp = client.post(
                f"/api/v1/documents/{doc_a_id}/explore-concept",
                headers=headers_a,
                json={"selected_text": "Perimeter network analysis"}
            )

            assert resp.status_code == 200
            body = resp.json()
            assert body["youtube_recommendations"] == []
            assert body["web_resources"] == []
            assert "explanation" in body

    @pytest.mark.asyncio
    async def test_youtube_tool_execution(self):
        """Verify search_youtube_videos handles queries and returns valid schema."""
        # Empty query
        res_empty = await search_youtube_videos("")
        assert res_empty == []

        # Real or mocked execution
        with patch("app.agents.tools.youtube_tool._search_youtube_sync") as mock_sync:
            mock_sync.return_value = [
                {
                    "title": "Tutorial",
                    "channel": "Tech",
                    "duration": "10:00",
                    "thumbnail": "http://thumb.jpg",
                    "url": "https://youtube.com/watch?v=abc"
                }
            ]
            res = await search_youtube_videos("cybersecurity reconnaissance", max_results=1)
            assert len(res) == 1
            assert res[0]["channel"] == "Tech"

    @pytest.mark.asyncio
    async def test_web_tool_execution(self):
        """Verify search_web_resources handles queries and returns valid schema."""
        # Empty query
        res_empty = await search_web_resources("")
        assert res_empty == []

        # Real or mocked execution
        with patch("app.agents.tools.web_tool._search_web_sync") as mock_sync:
            mock_sync.return_value = [
                {
                    "title": "Doc",
                    "domain": "example.com",
                    "snippet": "Sample snippet",
                    "url": "https://example.com/doc"
                }
            ]
            res = await search_web_resources("cybersecurity reconnaissance", max_results=1)
            assert len(res) == 1
            assert res[0]["domain"] == "example.com"

    @pytest.mark.asyncio
    async def test_no_prompt_leakage_on_missing_api_key(self, setup_agent_test_data):
        """When API key is absent or dummy, synthesis never leaks schema descriptions or 'Verified: A concise'."""
        data = setup_agent_test_data
        db = SessionLocal()
        user_a = data["user_a"]
        doc_a = data["doc_a"]

        agent = InferaAgent()
        # Ensure provider has dummy/no key
        agent.ai_provider.api_key = ""

        result = await agent.analyze_concept(
            db=db,
            user_id=user_a.id,
            document_id=doc_a.id,
            selected_text="Passive Reconnaissance"
        )
        db.close()

        # Assert no prompt leakage
        assert not result["concept_title"].startswith("Verified: A concise")
        assert "plain-english synthesis" not in result["explanation"].lower()
        assert "operational risk, vulnerability exposure" not in result["risk_or_significance"].lower()
        
        # Assert genuine grounded extractive synthesis
        assert "tata" in result["explanation"].lower() or doc_a.name in result["explanation"]
        assert len(result["evidence_quotes"]) > 0
        assert "Page 1" in result["explanation"] or result["citations"][0]["page"] == 1

    @pytest.mark.asyncio
    async def test_invalid_model_output_rejected(self, setup_agent_test_data):
        """If an LLM hallucinates prompt descriptions, InferaAgent rejects it and extracts authentic chunks."""
        data = setup_agent_test_data
        db = SessionLocal()
        user_a = data["user_a"]
        doc_a = data["doc_a"]

        agent = InferaAgent()
        with patch.object(agent.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_gen:
            # Simulate a provider that leaks schema descriptions
            mock_gen.return_value = {
                "concept_title": "Verified: A concise, high-impact title identifying the core concept (3-7 words).",
                "explanation": "Verified: Clear, plain-English synthesis of the concept strictly grounded in the provided document context (2-4 sentences).",
                "risk_or_significance": "Verified: Operational risk, vulnerability exposure, strategic impact, or compliance significance of this concept.",
                "attributes": [{"key": "Target", "value": "Extracted item 1 (Target)"}],
                "citations": [{"page": 1, "section": "General"}],
                "evidence_quotes": [],
                "status": "SUPPORTED",
                "search_queries": ["Extracted item 1 (Exactly 2 concise, high-signal English technical search queries)"]
            }

            result = await agent.analyze_concept(
                db=db,
                user_id=user_a.id,
                document_id=doc_a.id,
                selected_text="Passive Reconnaissance"
            )
            db.close()

            # Ensure prompt description was rejected and genuine content was extracted
            assert "concise, high-impact title" not in result["concept_title"].lower()
            assert "plain-english synthesis" not in result["explanation"].lower()
            assert not result["attributes"][0]["value"].startswith("Extracted item")
            assert not result["search_queries"][0].startswith("Extracted item")

    @pytest.mark.asyncio
    async def test_exact_evidence_grounding_quotes(self, setup_agent_test_data):
        """Verbatim evidence quotes must be exact substrings of candidate chunks with accurate page coordinates."""
        data = setup_agent_test_data
        db = SessionLocal()
        user_a = data["user_a"]
        doc_a = data["doc_a"]
        chunk_1 = data["chunk_1"]

        agent = InferaAgent()
        result = await agent.analyze_concept(
            db=db,
            user_id=user_a.id,
            document_id=doc_a.id,
            selected_text="Subdomains mail.tata.com"
        )
        db.close()

        quotes = result.get("evidence_quotes", [])
        assert len(quotes) > 0
        for q in quotes:
            # Must be an exact substring of chunk_1 content
            assert q["quote"] in chunk_1.content
            assert q["page"] == 1
            assert q["section"] in ("Passive Reconnaissance", "General")

    @pytest.mark.asyncio
    async def test_search_queries_sanitization_no_noise(self, setup_agent_test_data):
        """Search queries must strip internal dates, filenames, and internal prefixes."""
        data = setup_agent_test_data
        db = SessionLocal()
        user_a = data["user_a"]
        doc_a = data["doc_a"]

        agent = InferaAgent()
        result = await agent.analyze_concept(
            db=db,
            user_id=user_a.id,
            document_id=doc_a.id,
            selected_text="Round 1 - Target: tata.com | Date: 30 May 2026 | tata_recon.pdf"
        )
        db.close()

        queries = result.get("search_queries", [])
        assert len(queries) == 2
        for q in queries:
            assert "30 May 2026" not in q
            assert "tata_recon.pdf" not in q
            assert "Round 1 -" not in q
            assert len(q) > 5

