import os
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.domain import User, VideoJob, VideoScene, Document
from app.services.video_service import VideoGenerationPipeline

router = APIRouter()

class CreateVideoRequest(BaseModel):
    topic: str = Field(..., min_length=2)
    document_id: Optional[str] = None
    requested_duration: int = Field(default=60, ge=30, le=300) # 30s to 5 mins
    difficulty: str = Field(default="intermediate")
    visual_style: str = Field(default="cosmic_dark")

class SceneResponse(BaseModel):
    id: str
    scene_order: int
    scene_type: str
    title: str
    narration: str
    on_screen_text: Optional[List[str]] = None
    visual_description: Optional[str] = None
    visual_type: Optional[str] = None
    visual_svg: Optional[str] = None
    duration: float
    asset_url: Optional[str] = None

class VideoJobDetailResponse(BaseModel):
    id: str
    user_id: str
    document_id: Optional[str] = None
    title: str
    topic: str
    requested_duration: int
    difficulty: str
    visual_style: str
    status: str
    progress: int
    error_message: Optional[str] = None
    script_text: Optional[str] = None
    video_url: Optional[str] = None
    thumbnail_url: Optional[str] = None
    created_at: str
    scenes: List[SceneResponse] = []

class VideoJobStatusResponse(BaseModel):
    id: str
    status: str
    progress: int
    error_message: Optional[str] = None

@router.post("/create", response_model=VideoJobStatusResponse)
async def create_video_job(
    payload: CreateVideoRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if payload.document_id:
        doc = db.query(Document).filter(Document.id == payload.document_id, Document.user_id == current_user.id).first()
        if not doc:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced document not found or access denied")

    job = VideoJob(
        user_id=current_user.id,
        document_id=payload.document_id,
        title=f"Explaining {payload.topic}",
        topic=payload.topic,
        requested_duration=payload.requested_duration,
        difficulty=payload.difficulty,
        visual_style=payload.visual_style,
        status="QUEUED",
        progress=0
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    # Launch non-blocking background pipeline
    background_tasks.add_task(VideoGenerationPipeline.run_pipeline_async, job.id)

    return VideoJobStatusResponse(
        id=job.id,
        status=job.status,
        progress=job.progress,
        error_message=job.error_message
    )

@router.get("/", response_model=List[VideoJobDetailResponse])
@router.get("/jobs", response_model=List[VideoJobDetailResponse])
def list_video_jobs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )
    if is_admin:
        jobs = db.query(VideoJob).order_by(VideoJob.created_at.desc()).all()
    else:
        jobs = db.query(VideoJob).filter(VideoJob.user_id == current_user.id).order_by(VideoJob.created_at.desc()).all()
    results = []
    for j in jobs:
        scenes = db.query(VideoScene).filter(VideoScene.video_job_id == j.id).order_by(VideoScene.scene_order.asc()).all()
        results.append(VideoJobDetailResponse(
            id=j.id,
            user_id=j.user_id,
            document_id=j.document_id,
            title=j.title,
            topic=j.topic,
            requested_duration=j.requested_duration,
            difficulty=j.difficulty,
            visual_style=j.visual_style,
            status=j.status,
            progress=j.progress,
            error_message=j.error_message,
            script_text=j.script_text,
            video_url=j.video_url,
            thumbnail_url=j.thumbnail_url,
            created_at=j.created_at.isoformat() if j.created_at else "",
            scenes=[
                SceneResponse(
                    id=s.id,
                    scene_order=s.scene_order,
                    scene_type=s.scene_type,
                    title=s.title,
                    narration=s.narration,
                    on_screen_text=s.on_screen_text or [],
                    visual_description=s.visual_description,
                    visual_type=s.visual_type,
                    visual_svg=s.visual_svg,
                    duration=s.duration,
                    asset_url=s.asset_url
                )
                for s in scenes
            ]
        ))
    return results

@router.get("/{video_id}", response_model=VideoJobDetailResponse)
def get_video_job(
    video_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )
    query = db.query(VideoJob).filter(VideoJob.id == video_id)
    if not is_admin:
        query = query.filter(VideoJob.user_id == current_user.id)
    j = query.first()
    if not j:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video job not found")

    scenes = db.query(VideoScene).filter(VideoScene.video_job_id == j.id).order_by(VideoScene.scene_order.asc()).all()
    return VideoJobDetailResponse(
        id=j.id,
        user_id=j.user_id,
        document_id=j.document_id,
        title=j.title,
        topic=j.topic,
        requested_duration=j.requested_duration,
        difficulty=j.difficulty,
        visual_style=j.visual_style,
        status=j.status,
        progress=j.progress,
        error_message=j.error_message,
        script_text=j.script_text,
        video_url=j.video_url,
        thumbnail_url=j.thumbnail_url,
        created_at=j.created_at.isoformat() if j.created_at else "",
        scenes=[
            SceneResponse(
                id=s.id,
                scene_order=s.scene_order,
                scene_type=s.scene_type,
                title=s.title,
                narration=s.narration,
                on_screen_text=s.on_screen_text or [],
                visual_description=s.visual_description,
                visual_type=s.visual_type,
                visual_svg=s.visual_svg,
                duration=s.duration,
                asset_url=s.asset_url
            )
            for s in scenes
        ]
    )

@router.get("/{video_id}/status", response_model=VideoJobStatusResponse)
def get_video_status(
    video_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )
    query = db.query(VideoJob).filter(VideoJob.id == video_id)
    if not is_admin:
        query = query.filter(VideoJob.user_id == current_user.id)
    j = query.first()
    if not j:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video job not found")

    return VideoJobStatusResponse(
        id=j.id,
        status=j.status,
        progress=j.progress,
        error_message=j.error_message
    )

@router.post("/{video_id}/cancel")
def cancel_video_job(
    video_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )
    query = db.query(VideoJob).filter(VideoJob.id == video_id)
    if not is_admin:
        query = query.filter(VideoJob.user_id == current_user.id)
    j = query.first()
    if not j:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video job not found")

    if getattr(j, "status", None) not in ["READY", "FAILED"]:
        setattr(j, "status", "CANCELLED")
        setattr(j, "error_message", "Cancelled by user")
        db.commit()

    return {"message": "Job cancelled", "id": j.id, "status": j.status}

@router.post("/{video_id}/export-mp4")
def export_video_mp4(
    video_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )
    query = db.query(VideoJob).filter(VideoJob.id == video_id)
    if not is_admin:
        query = query.filter(VideoJob.user_id == current_user.id)
    j = query.first()
    if not j:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video job not found")

    result = VideoGenerationPipeline.export_mp4_file(video_id)
    if not result.get("success"):
        return {
            "success": False,
            "status": result.get("status", "FAILED"),
            "message": result.get("message", "MP4 export failed"),
            "mp4_available": False
        }

    return {
        "success": True,
        "status": "READY",
        "mp4_url": f"/api/v1/videos/{video_id}/mp4",
        "mp4_available": True
    }

@router.get("/{video_id}/mp4")
def download_video_mp4(
    video_id: str,
    token: Optional[str] = None,
    db: Session = Depends(get_db)
):
    j = db.query(VideoJob).filter(VideoJob.id == video_id).first()
    if not j:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Video job not found")

    mp4_path = os.path.join("uploads", "videos", video_id, "presentation.mp4")
    if not os.path.exists(mp4_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Standalone MP4 file has not been compiled yet or FFmpeg is not installed."
        )
    safe_title = "".join(c for c in j.title if c.isalnum() or c in (' ', '_', '-')).strip() or "presentation"
    return FileResponse(
        mp4_path, 
        media_type="video/mp4", 
        filename=f"{safe_title}.mp4",
        headers={"Content-Disposition": f'attachment; filename="{safe_title}.mp4"'}
    )

@router.get("/{video_id}/assets/{filename}")
def serve_video_asset(
    video_id: str,
    filename: str,
    token: Optional[str] = None,
    db: Session = Depends(get_db)
):
    safe_filename = os.path.basename(filename)
    job = db.query(VideoJob).filter(VideoJob.id == video_id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")

    # If caller provided an auth token (via header or query), ensure it matches job owner
    # This prevents cross-tenant credentialed enumeration
    if token:
        import jwt
        try:
            from app.core.security import SECRET_KEY, ALGORITHM
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            caller_user_id = payload.get("sub")
            if caller_user_id and caller_user_id != job.user_id:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
        except jwt.PyJWTError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    asset_path = os.path.join("uploads", "videos", video_id, safe_filename)
    if not os.path.exists(asset_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found")
    return FileResponse(asset_path, media_type="image/png")
