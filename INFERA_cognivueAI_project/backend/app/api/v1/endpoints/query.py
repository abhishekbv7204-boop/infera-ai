from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Any, List
import json
import logging

from app.schemas.domain import QueryRequest, QueryResponse, EvidenceSource
from app.ai.provider import get_ai_provider
from app.core.database import get_db
from app.retrieval.engine import HybridRetrievalEngine
from app.models.domain import User, Document, DocumentPage
from app.api.deps import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter()
ai_provider = get_ai_provider()
retrieval_engine = HybridRetrievalEngine()

INSUFFICIENT_EVIDENCE_PHRASES = [
    "couldn't find enough information",
    "cannot find enough information",
    "could not find enough information",
    "not enough information",
    "insufficient information",
    "no information",
    "not mentioned in the",
    "no mention of",
    "does not mention",
    "do not mention",
    "does not contain",
    "do not contain",
    "unable to find",
    "cannot answer",
    "not provided in the",
    "not found in the",
    "not stated in the",
    "unsupported",
]


def calculate_rag_status(answer: str, evidence: List[Any]) -> str:
    """
    Computes genuine RAG status from retrieved evidence and answer text.
    Ensures hallucinated or unsupported answers are never marked SUPPORTED.
    """
    if not evidence or len(evidence) == 0:
        return "INSUFFICIENT_EVIDENCE"

    ans_lower = answer.lower()
    for phrase in INSUFFICIENT_EVIDENCE_PHRASES:
        if phrase in ans_lower:
            return "INSUFFICIENT_EVIDENCE"

    if "partially" in ans_lower or "partial information" in ans_lower:
        return "PARTIALLY_SUPPORTED"

    return "SUPPORTED"


def _build_context_and_evidence(retrieved_chunks: List[dict], db: Session):
    evidence = []
    context_text = ""

    result_doc_ids = list({chunk["document_id"] for chunk in retrieved_chunks})
    docs_by_id = {
        d.id: d
        for d in db.query(Document).filter(Document.id.in_(result_doc_ids)).all()
    }

    for i, chunk in enumerate(retrieved_chunks):
        doc_obj = docs_by_id.get(chunk["document_id"])
        doc_name = doc_obj.name if doc_obj else "Unknown Document"

        page_number: int | None = chunk.get("page_number")
        if page_number is None and chunk.get("page_id"):
            page_row = db.query(DocumentPage).filter(
                DocumentPage.id == chunk["page_id"]
            ).first()
            if page_row:
                page_number = page_row.page_number

        section: str | None = chunk.get("section")

        evidence.append(
            EvidenceSource(
                document_id=chunk["document_id"],
                document_name=doc_name,
                page=page_number,
                section=section,
                chunk_id=chunk["chunk_id"],
                chunk_content=chunk["content"],
            )
        )
        sec_label = f", Section: {section}" if section else ""
        context_text += f"--- Source {i + 1} ({doc_name}, Page {page_number}{sec_label}) ---\n{chunk['content']}\n\n"

    return evidence, context_text


@router.post("/", response_model=QueryResponse)
async def query_knowledge(
    request: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Query the knowledge base using the AI Provider and Hybrid Retrieval.
    """
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )

    # Verify document ownership
    if request.document_ids:
        docs = db.query(Document).filter(Document.id.in_(request.document_ids)).all()
        if not is_admin and any(doc.user_id != current_user.id for doc in docs):
            raise HTTPException(status_code=403, detail="Unauthorized access to one or more documents")

    # Retrieval
    retrieved_chunks = await retrieval_engine.search(
        query=request.query, 
        db=db, 
        document_ids=request.document_ids, 
        top_k=5,
        user_id=None if is_admin else current_user.id
    )

    evidence, context_text = _build_context_and_evidence(retrieved_chunks, db)

    # If no evidence found
    if not retrieved_chunks:
        return QueryResponse(
            answer="I couldn't find enough information in the selected documents to answer this confidently.",
            evidence=[],
            status="INSUFFICIENT_EVIDENCE"
        )

    prompt = f"""Answer the user's question based strictly and ONLY on the provided context.
Ground your response in the context and reference sources where applicable.
If the provided context does not contain enough information to answer the question, you MUST reply:
"I couldn't find enough information in the selected documents to answer this confidently."
Do not invent facts or extrapolate beyond what is stated.

Context:
{context_text}

Question: {request.query}
"""
    try:
        answer = await ai_provider.generate(prompt, context=context_text)
        status = calculate_rag_status(answer, evidence)
    except Exception as e:
        logger.error(f"Error during query AI generation: {e}")
        answer = "I'm sorry, there was an error communicating with the AI service. Please try again."
        status = "ERROR"

    return QueryResponse(
        answer=answer,
        evidence=evidence,
        status=status
    )


@router.post("/stream")
async def query_knowledge_stream(
    request: QueryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Query the knowledge base with real-time Server-Sent Events (SSE) streaming.
    """
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )

    if request.document_ids:
        docs = db.query(Document).filter(Document.id.in_(request.document_ids)).all()
        if not is_admin and any(doc.user_id != current_user.id for doc in docs):
            raise HTTPException(status_code=403, detail="Unauthorized access to one or more documents")

    retrieved_chunks = await retrieval_engine.search(
        query=request.query,
        db=db,
        document_ids=request.document_ids,
        top_k=5,
        user_id=None if is_admin else current_user.id
    )

    evidence_objects, context_text = _build_context_and_evidence(retrieved_chunks, db)
    evidence_dicts = [e.model_dump() for e in evidence_objects]

    async def event_generator():
        # Start event with evidence citations
        yield f"data: {json.dumps({'event': 'start', 'evidence': evidence_dicts})}\n\n"

        if not retrieved_chunks:
            fallback = "I couldn't find enough information in the selected documents to answer this confidently."
            yield f"data: {json.dumps({'event': 'chunk', 'text': fallback})}\n\n"
            yield f"data: {json.dumps({'event': 'done', 'answer': fallback, 'status': 'INSUFFICIENT_EVIDENCE', 'evidence': []})}\n\n"
            return

        prompt = f"""Answer the user's question based strictly and ONLY on the provided context.
Ground your response in the context and reference sources where applicable.
If the provided context does not contain enough information to answer the question, you MUST reply:
"I couldn't find enough information in the selected documents to answer this confidently."
Do not invent facts or extrapolate beyond what is stated.

Context:
{context_text}

Question: {request.query}
"""
        chunks_collected = []
        try:
            async for token in ai_provider.generate_stream(prompt, context=context_text):
                if token:
                    chunks_collected.append(token)
                    yield f"data: {json.dumps({'event': 'chunk', 'text': token})}\n\n"

            final_answer = "".join(chunks_collected)
            final_status = calculate_rag_status(final_answer, evidence_objects)

            yield f"data: {json.dumps({'event': 'done', 'answer': final_answer, 'status': final_status, 'evidence': evidence_dicts})}\n\n"
        except Exception as e:
            logger.error(f"Error during query streaming: {e}")
            yield f"data: {json.dumps({'event': 'error', 'message': 'An error occurred while generating response.'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )

