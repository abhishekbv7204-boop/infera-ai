import os
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.domain import User, Document
from app.agents.youtube_agent import YouTubeResearchAgent

router = APIRouter()

class VideoRecommendationItem(BaseModel):
    title: str
    url: str
    thumbnail_url: Optional[str] = None
    channel: Optional[str] = None
    duration: Optional[str] = None
    relevance_explanation: Optional[str] = None
    difficulty: Optional[str] = "all"

class ResearchStatusResponse(BaseModel):
    official_api_configured: bool
    provider_name: str
    free_tier_active: bool

@router.get("/status", response_model=ResearchStatusResponse)
def get_research_status():
    api_key = os.getenv("YOUTUBE_API_KEY", "").strip()
    return ResearchStatusResponse(
        official_api_configured=bool(api_key),
        provider_name="YouTube Data API v3" if api_key else "Open Video Search (Zero-Key)",
        free_tier_active=True
    )

@router.get("/videos", response_model=List[VideoRecommendationItem])
async def search_videos(
    topic: str = Query(..., min_length=2),
    document_id: Optional[str] = Query(None),
    difficulty: str = Query("all"),
    max_results: int = Query(6, ge=1, le=12),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if document_id:
        doc = db.query(Document).filter(Document.id == document_id, Document.user_id == current_user.id).first()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found or access denied")
    
    videos = await YouTubeResearchAgent.get_recommended_videos(
        db=db,
        topic=topic,
        document_id=document_id,
        difficulty=difficulty,
        max_results=max_results
    )
    return [VideoRecommendationItem(**v) for v in videos]
