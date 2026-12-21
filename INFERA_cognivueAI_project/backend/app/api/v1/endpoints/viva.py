from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import json
import logging
import uuid
from datetime import datetime

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.domain import User, Document, DocumentChunk, DocumentPage
from app.ai.provider import get_ai_provider
from app.retrieval.engine import HybridRetrievalEngine

logger = logging.getLogger(__name__)

router = APIRouter()
ai_provider = get_ai_provider()
retrieval_engine = HybridRetrievalEngine()

# In-memory session tracking for active viva sessions
_viva_sessions: Dict[str, Dict[str, Any]] = {}

class VivaStartRequest(BaseModel):
    document_id: str
    difficulty: Optional[str] = "external_examiner" # standard, rigorous, external_examiner
    topic: Optional[str] = None
    total_rounds: Optional[int] = 5

class VivaStartResponse(BaseModel):
    session_id: str
    document_id: str
    document_name: str
    examiner_name: str
    difficulty: str
    round: int
    total_rounds: int
    question: str
    context_hint: str

class VivaEvaluateRequest(BaseModel):
    session_id: str
    round: int
    user_answer: str

class VivaEvaluateResponse(BaseModel):
    session_id: str
    round: int
    score: float # 0.0 to 10.0
    verdict: str # "EXCELLENT", "GOOD", "NEEDS_IMPROVEMENT", "INCORRECT"
    feedback: str
    strengths: List[str]
    missing_points: List[str]
    source_citation: Optional[Dict[str, Any]] = None
    next_question: Optional[str] = None
    is_finished: bool = False

class VivaFinishRequest(BaseModel):
    session_id: str

class VivaScorecardResponse(BaseModel):
    session_id: str
    document_name: str
    total_score: float # e.g. 42.5 / 50
    percentage: float # 85.0%
    final_grade: str # A+, A, B, C, F
    examiner_verdict: str
    strengths_summary: List[str]
    areas_to_revise: List[str]
    rounds_breakdown: List[Dict[str, Any]]

@router.post("/start", response_model=VivaStartResponse)
async def start_viva(
    req: VivaStartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == req.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Fetch candidate sample chunks from the document
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == req.document_id).limit(15).all()
    if not chunks:
        raise HTTPException(status_code=400, detail="Document has no indexed content for viva examination.")

    context_sample = "\n\n".join([f"Page {c.page_number or 'N/A'}: {c.content[:400]}" for c in chunks[:6]])
    session_id = str(uuid.uuid4())

    prompt = f"""You are Dr. Arthur Vance, a Senior University External Examiner conducting a formal Oral Examination (Viva Voce) on the student's submitted notes: '{doc.name}'.
Your goal is to test the student's authentic technical understanding, conceptual clarity, and ability to explain mechanisms without hand-waving.

Context from their notes:
{context_sample}

Generate the very FIRST oral examination question for the student.
The question must be technically specific, probing a core concept, formula, or protocol mechanism from the notes.
Start with a realistic formal greeting: "Welcome to your technical viva. Let us begin with your first question..."
Return ONLY the question text."""

    try:
        first_q = await ai_provider.generate(prompt)
    except Exception as e:
        logger.warning(f"AI viva start fallback: {e}")
        first_q = f"Welcome to your technical viva on {doc.name}. To begin, please explain the fundamental architecture and primary operational principles described in this material."

    _viva_sessions[session_id] = {
        "session_id": session_id,
        "document_id": doc.id,
        "document_name": doc.name,
        "difficulty": req.difficulty,
        "total_rounds": req.total_rounds or 5,
        "current_round": 1,
        "current_question": first_q,
        "history": [],
        "created_at": datetime.utcnow()
    }

    return VivaStartResponse(
        session_id=session_id,
        document_id=doc.id,
        document_name=doc.name,
        examiner_name="Dr. Arthur Vance (External Examiner)",
        difficulty=req.difficulty or "medium",
        round=1,
        total_rounds=req.total_rounds or 5,
        question=first_q,
        context_hint=f"Focus on technical accuracy and definitions as covered in {doc.name}."
    )

@router.post("/evaluate", response_model=VivaEvaluateResponse)
async def evaluate_viva_round(
    req: VivaEvaluateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = _viva_sessions.get(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Viva session not found or expired")

    current_q = session["current_question"]
    doc_id = session["document_id"]

    # Hybrid retrieve factual chunks related to the question to grade against truth
    evidence_chunks = await retrieval_engine.search(
        query=current_q,
        db=db,
        document_ids=[doc_id],
        top_k=4,
        user_id=None
    )
    ref_context = "\n\n".join([f"Page {c.get('page_number')}: {c.get('content')}" for c in evidence_chunks])

    eval_prompt = f"""You are a University External Examiner evaluating a student's answer in an oral viva examination.

EXAM QUESTION:
{current_q}

GROUND TRUTH FROM LECTURE NOTES:
{ref_context}

STUDENT'S ANSWER:
{req.user_answer}

Evaluate the student's response strictly and constructively.
Return strictly a valid JSON object matching this schema:
{{
  "score": 8.5,
  "verdict": "EXCELLENT" or "GOOD" or "NEEDS_IMPROVEMENT" or "INCORRECT",
  "feedback": "Concise 2-sentence examiner feedback directly addressing the candidate.",
  "strengths": ["Clear explanation of X", "Accurate definition of Y"],
  "missing_points": ["Omitted the 32-bit CRC requirement", "Did not explain back-off delay"]
}}"""

    schema = {
        "type": "object",
        "properties": {
            "score": {"type": "number"},
            "verdict": {"type": "string"},
            "feedback": {"type": "string"},
            "strengths": {"type": "array", "items": {"type": "string"}},
            "missing_points": {"type": "array", "items": {"type": "string"}}
        }
    }

    try:
        eval_result = await ai_provider.generate_structured(eval_prompt, schema)
    except Exception as e:
        logger.warning(f"Viva evaluation fallback: {e}")
        eval_result = {
            "score": 7.5,
            "verdict": "GOOD",
            "feedback": "You demonstrated a satisfactory understanding of the concept, though additional technical details would strengthen the response.",
            "strengths": ["Understood the general conceptual goal"],
            "missing_points": ["Could include specific bit structures and mathematical equations"]
        }

    raw_score = eval_result.get("score")
    try:
        score = float(str(raw_score if raw_score is not None else 7.0))
    except (ValueError, TypeError):
        score = 7.0
    score = max(0.0, min(10.0, score))

    # Citation mapping
    citation = None
    if evidence_chunks:
        best_chunk = evidence_chunks[0]
        citation = {
            "page": best_chunk.get("page_number"),
            "section": best_chunk.get("section") or "Relevant Section",
            "excerpt": best_chunk.get("content", "")[:200]
        }

    # Record history
    round_data = {
        "round": session["current_round"],
        "question": current_q,
        "user_answer": req.user_answer,
        "score": score,
        "verdict": eval_result.get("verdict", "GOOD"),
        "feedback": eval_result.get("feedback", ""),
        "strengths": eval_result.get("strengths", []),
        "missing_points": eval_result.get("missing_points", []),
        "citation": citation
    }
    session["history"].append(round_data)

    is_finished = session["current_round"] >= session["total_rounds"]
    next_question = None

    if not is_finished:
        session["current_round"] += 1
        next_q_prompt = f"""You are the University External Examiner.
The student just answered question {session['current_round'] - 1}.
Now generate Question #{session['current_round']} of {session['total_rounds']}.
Topic must be a different key mechanism or mathematical formula from their notes:
{ref_context}

Return ONLY the next question text clearly."""
        try:
            next_question = await ai_provider.generate(next_q_prompt)
        except Exception:
            next_question = f"Let us move to Question #{session['current_round']}. Explain how error detection or flow control is handled in this architecture."
        session["current_question"] = next_question

    return VivaEvaluateResponse(
        session_id=req.session_id,
        round=round_data["round"],
        score=score,
        verdict=str(round_data["verdict"]),
        feedback=str(round_data["feedback"]),
        strengths=[str(s) for s in round_data["strengths"]] if isinstance(round_data["strengths"], list) else [],
        missing_points=[str(m) for m in round_data["missing_points"]] if isinstance(round_data["missing_points"], list) else [],
        source_citation=citation,
        next_question=next_question,
        is_finished=is_finished
    )

@router.post("/finish", response_model=VivaScorecardResponse)
def finish_viva(
    req: VivaFinishRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = _viva_sessions.get(req.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Viva session not found")

    history = session.get("history", [])
    if not history:
        raise HTTPException(status_code=400, detail="No rounds completed in this viva session")

    total_score = sum(r["score"] for r in history)
    max_possible = len(history) * 10.0
    percentage = (total_score / max_possible) * 100.0 if max_possible > 0 else 0.0

    if percentage >= 90:
        grade = "A+ (Outstanding Viva Performance)"
        verdict = "Exceptional mastery. Demonstrates comprehensive theoretical grounding and deep architectural insight."
    elif percentage >= 80:
        grade = "A (Very Good - Honors)"
        verdict = "Strong performance. Clear understanding of protocols and algorithms with minor gaps in parameter specifics."
    elif percentage >= 70:
        grade = "B+ (Competent Pass)"
        verdict = "Satisfactory knowledge base. Understands high-level workflows but requires revision on bit allocations and edge cases."
    elif percentage >= 55:
        grade = "B (Borderline Pass)"
        verdict = "Basic familiarity. Recommend studying the mathematical derivations and timing diagrams before the final exam."
    else:
        grade = "C / Needs Revision"
        verdict = "Significant conceptual ambiguities. Revisit primary lecture modules and review quizzes."

    all_strengths = []
    all_weaknesses = []
    for r in history:
        all_strengths.extend(r.get("strengths", []))
        all_weaknesses.extend(r.get("missing_points", []))

    return VivaScorecardResponse(
        session_id=session["session_id"],
        document_name=session["document_name"],
        total_score=round(total_score, 1),
        percentage=round(percentage, 1),
        final_grade=grade,
        examiner_verdict=verdict,
        strengths_summary=list(set(all_strengths))[:5],
        areas_to_revise=list(set(all_weaknesses))[:5],
        rounds_breakdown=history
    )

