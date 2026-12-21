from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.domain import User, LearningSession, LearningQuiz, Document
from app.agents.learning_agent import LearningAgent

router = APIRouter()

class CreateLearningRequest(BaseModel):
    document_id: Optional[str] = None
    custom_text: Optional[str] = None
    difficulty: str = Field(default="intermediate")
    topic_hint: Optional[str] = None

class QuizItemResponse(BaseModel):
    id: str
    question: str
    options: List[str]
    correct_index: int
    explanation: Optional[str] = None
    user_selected_index: Optional[int] = None
    is_correct: Optional[bool] = None

class LearningSessionResponse(BaseModel):
    id: str
    user_id: str
    document_id: Optional[str] = None
    title: str
    difficulty: str
    summary: Optional[str] = None
    simple_explanation: Optional[str] = None
    deep_dive: Optional[str] = None
    key_terms: Optional[List[Dict[str, Any]]] = None
    real_world_examples: Optional[List[str]] = None
    learning_sequence: Optional[List[str]] = None
    created_at: str
    quizzes: List[QuizItemResponse] = []

class SubmitQuizRequest(BaseModel):
    selected_index: int = Field(..., ge=0)

class SubmitQuizResponse(BaseModel):
    quiz_id: str
    selected_index: int
    correct_index: int
    is_correct: bool
    explanation: Optional[str] = None

@router.post("/create", response_model=LearningSessionResponse)
async def create_learning_session(
    payload: CreateLearningRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        session = await LearningAgent.generate_learning_package(
            db=db,
            user_id=current_user.id,
            document_id=payload.document_id,
            custom_text=payload.custom_text,
            difficulty=payload.difficulty,
            topic_hint=payload.topic_hint
        )
        quizzes = db.query(LearningQuiz).filter(LearningQuiz.session_id == session.id).all()
        return LearningSessionResponse(
            id=session.id,
            user_id=session.user_id,
            document_id=session.document_id,
            title=session.title,
            difficulty=session.difficulty,
            summary=session.summary,
            simple_explanation=session.simple_explanation,
            deep_dive=session.deep_dive,
            key_terms=session.key_terms or [],
            real_world_examples=session.real_world_examples or [],
            learning_sequence=session.learning_sequence or [],
            created_at=session.created_at.isoformat() if session.created_at else "",
            quizzes=[
                QuizItemResponse(
                    id=q.id,
                    question=q.question,
                    options=q.options or [],
                    correct_index=q.correct_index,
                    explanation=q.explanation,
                    user_selected_index=q.user_selected_index,
                    is_correct=q.is_correct
                )
                for q in quizzes
            ]
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Learning generation failed: {e}")

@router.get("/sessions", response_model=List[LearningSessionResponse])
def list_learning_sessions(
    document_id: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(LearningSession).filter(LearningSession.user_id == current_user.id)
    if document_id:
        query = query.filter(LearningSession.document_id == document_id)
    sessions = query.order_by(LearningSession.created_at.desc()).all()

    results = []
    for s in sessions:
        quizzes = db.query(LearningQuiz).filter(LearningQuiz.session_id == s.id).all()
        results.append(LearningSessionResponse(
            id=s.id,
            user_id=s.user_id,
            document_id=s.document_id,
            title=s.title,
            difficulty=s.difficulty,
            summary=s.summary,
            simple_explanation=s.simple_explanation,
            deep_dive=s.deep_dive,
            key_terms=s.key_terms or [],
            real_world_examples=s.real_world_examples or [],
            learning_sequence=s.learning_sequence or [],
            created_at=s.created_at.isoformat() if s.created_at else "",
            quizzes=[
                QuizItemResponse(
                    id=q.id,
                    question=q.question,
                    options=q.options or [],
                    correct_index=q.correct_index,
                    explanation=q.explanation,
                    user_selected_index=q.user_selected_index,
                    is_correct=q.is_correct
                )
                for q in quizzes
            ]
        ))
    return results

@router.get("/sessions/{session_id}", response_model=LearningSessionResponse)
def get_learning_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    s = db.query(LearningSession).filter(LearningSession.id == session_id, LearningSession.user_id == current_user.id).first()
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning session not found")
    
    quizzes = db.query(LearningQuiz).filter(LearningQuiz.session_id == s.id).all()
    return LearningSessionResponse(
        id=s.id,
        user_id=s.user_id,
        document_id=s.document_id,
        title=s.title,
        difficulty=s.difficulty,
        summary=s.summary,
        simple_explanation=s.simple_explanation,
        deep_dive=s.deep_dive,
        key_terms=s.key_terms or [],
        real_world_examples=s.real_world_examples or [],
        learning_sequence=s.learning_sequence or [],
        created_at=s.created_at.isoformat() if s.created_at else "",
        quizzes=[
            QuizItemResponse(
                id=q.id,
                question=q.question,
                options=q.options or [],
                correct_index=q.correct_index,
                explanation=q.explanation,
                user_selected_index=q.user_selected_index,
                is_correct=q.is_correct
            )
            for q in quizzes
        ]
    )

@router.post("/sessions/{session_id}/quizzes/{quiz_id}/submit", response_model=SubmitQuizResponse)
def submit_quiz_answer(
    session_id: str,
    quiz_id: str,
    payload: SubmitQuizRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    s = db.query(LearningSession).filter(LearningSession.id == session_id, LearningSession.user_id == current_user.id).first()
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Learning session not found")

    quiz = db.query(LearningQuiz).filter(LearningQuiz.id == quiz_id, LearningQuiz.session_id == session_id).first()
    if not quiz:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz question not found")

    is_correct = (payload.selected_index == quiz.correct_index)
    setattr(quiz, "user_selected_index", payload.selected_index)
    setattr(quiz, "is_correct", is_correct)
    db.commit()

    return SubmitQuizResponse(
        quiz_id=quiz.id,
        selected_index=payload.selected_index,
        correct_index=quiz.correct_index,
        is_correct=is_correct,
        explanation=quiz.explanation
    )
