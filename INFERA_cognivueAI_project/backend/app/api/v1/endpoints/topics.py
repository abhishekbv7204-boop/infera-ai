from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.domain import User, Document, DocumentTopic, VideoJob
from app.services.topic_extractor import TopicExtractor
from app.services.topic_youtube_service import TopicYouTubeService
from app.services.video_service import VideoGenerationPipeline

router = APIRouter()

class TopicItemResponse(BaseModel):
    id: str
    topic_id: str
    title: str
    module: str
    order: int
    start_page: int
    end_page: int
    page_range: str
    source_chunk_count: int
    summary: Optional[str] = None
    prerequisites: List[str] = []
    related_topics: List[str] = []
    difficulty: str
    estimated_learning_time: str
    visual_type: str
    is_validated: bool
    evidence_snippet: Optional[str] = None

class DocumentTopicsResponse(BaseModel):
    document_id: str
    course_title: str
    source_file: str
    page_count: int
    total_topics: int
    modules: Dict[str, List[TopicItemResponse]]
    learning_path: List[Dict[str, Any]]
    topics: List[TopicItemResponse]

class GenerateTopicVideoRequest(BaseModel):
    requested_duration: int = 60
    visual_style: str = "cosmic_dark"

class VideoJobCreatedResponse(BaseModel):
    id: str
    topic_id: Optional[str] = None
    title: str
    topic: str
    module: Optional[str] = None
    status: str
    progress: int

@router.get("/documents/{document_id}/topics", response_model=DocumentTopicsResponse)
def get_document_topics(
    document_id: str,
    force_refresh: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    
    try:
        data = TopicExtractor.extract_topics_for_document(db, document_id, force=force_refresh)
        return DocumentTopicsResponse(**data)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Topic extraction failed: {str(e)}")

@router.post("/documents/{document_id}/extract-topics", response_model=DocumentTopicsResponse)
def force_extract_topics(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_document_topics(document_id=document_id, force_refresh=True, db=db, current_user=current_user)

@router.get("/documents/{document_id}/topics/{topic_id}/recommendations")
async def get_topic_youtube_recommendations(
    document_id: str,
    topic_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return await TopicYouTubeService.get_recommendations_for_topic(db, document_id, topic_id)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to fetch recommendations: {str(e)}")

@router.post("/videos/topics/{topic_id}/generate", response_model=VideoJobCreatedResponse)
async def generate_video_for_topic(
    topic_id: str,
    payload: GenerateTopicVideoRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    topic = db.query(DocumentTopic).filter(
        (DocumentTopic.topic_id == topic_id) | (DocumentTopic.id == topic_id)
    ).first()
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Topic {topic_id} not found")

    job = VideoJob(
        user_id=current_user.id,
        document_id=topic.document_id,
        topic_id=topic.topic_id,
        module=topic.module,
        scope="topic",
        title=f"{topic.module}: {topic.title}",
        topic=topic.title,
        requested_duration=payload.requested_duration,
        difficulty=topic.difficulty,
        visual_style=payload.visual_style,
        status="QUEUED",
        progress=0
    )
    db.add(job)
    db.commit()

    background_tasks.add_task(VideoGenerationPipeline.run_pipeline_async, job.id)

    return VideoJobCreatedResponse(
        id=job.id,
        topic_id=topic.topic_id,
        title=job.title,
        topic=job.topic,
        module=job.module,
        status=job.status,
        progress=job.progress
    )

@router.post("/videos/course/{document_id}/generate", response_model=VideoJobCreatedResponse)
async def generate_complete_course_video(
    document_id: str,
    payload: GenerateTopicVideoRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    job = VideoJob(
        user_id=current_user.id,
        document_id=document_id,
        scope="course",
        title=f"Complete Course: {doc.name}",
        topic=doc.name,
        requested_duration=min(300, payload.requested_duration * 2),
        difficulty="all",
        visual_style=payload.visual_style,
        status="QUEUED",
        progress=0
    )
    db.add(job)
    db.commit()

    background_tasks.add_task(VideoGenerationPipeline.run_pipeline_async, job.id)

    return VideoJobCreatedResponse(
        id=job.id,
        title=job.title,
        topic=job.topic,
        status=job.status,
        progress=job.progress
    )
