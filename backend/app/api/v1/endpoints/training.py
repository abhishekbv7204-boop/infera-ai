from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Body
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

from app.core.database import get_db
from app.api.deps import get_current_user, get_current_user_optional
from app.models.domain import User, TrainingDataset, DatasetSample, DatasetAnnotation, TrainingJob
from app.services.training_studio_service import training_studio_service

router = APIRouter()

# -------------------------------------------------------------
# Schemas
# -------------------------------------------------------------
class CreateDatasetRequest(BaseModel):
    name: str = Field(..., min_length=2)
    description: Optional[str] = None
    language: str = "en-hi"
    script: str = "Devanagari/Latin"
    version: str = "1.0.0"

class CreateAnnotationRequest(BaseModel):
    bbox_x: float = Field(..., ge=0.0, le=1.0)
    bbox_y: float = Field(..., ge=0.0, le=1.0)
    bbox_w: float = Field(..., ge=0.0, le=1.0)
    bbox_h: float = Field(..., ge=0.0, le=1.0)
    ground_truth: str = Field(..., min_length=1)
    language: str = "en"
    is_medicine_name: bool = False
    is_dosage: bool = False
    is_unreadable: bool = False

class StartTrainingJobRequest(BaseModel):
    dataset_id: str
    model_type: str = "microsoft/trocr-base-handwritten"
    total_epochs: int = Field(default=5, ge=1, le=50)
    batch_size: int = Field(default=4, ge=1, le=32)
    learning_rate: float = Field(default=5e-5, ge=1e-6, le=1e-3)

class JobActionRequest(BaseModel):
    action: str = Field(..., pattern="^(pause|resume|cancel)$")

# -------------------------------------------------------------
# Hardware Inspection
# -------------------------------------------------------------
@router.get("/hardware")
def get_training_hardware():
    """Inspects host machine GPU, VRAM, RAM, and CPU for custom training."""
    return training_studio_service.inspect_hardware()

# -------------------------------------------------------------
# Dataset Endpoints
# -------------------------------------------------------------
@router.get("/datasets")
def list_training_datasets(db: Session = Depends(get_db)):
    return training_studio_service.list_datasets()

@router.post("/datasets")
def create_training_dataset(payload: CreateDatasetRequest):
    return training_studio_service.create_dataset(
        name=payload.name,
        description=payload.description,
        language=payload.language,
        script=payload.script,
        version=payload.version
    )

@router.get("/datasets/{dataset_id}")
def get_training_dataset(dataset_id: str, db: Session = Depends(get_db)):
    dataset = db.query(TrainingDataset).filter(TrainingDataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    samples = db.query(DatasetSample).filter(DatasetSample.dataset_id == dataset_id).all()
    sample_list = []
    for s in samples:
        anns_count = len(s.annotations)
        sample_list.append({
            "id": s.id,
            "filename": s.original_filename,
            "width": s.width,
            "height": s.height,
            "split": s.split,
            "is_verified": s.is_verified,
            "annotations_count": anns_count,
            "image_url": f"/api/v1/training/samples/{s.id}/image"
        })

    return {
        "id": dataset.id,
        "name": dataset.name,
        "description": dataset.description,
        "language": dataset.language,
        "script": dataset.script,
        "version": dataset.version,
        "total_samples": len(samples),
        "verified_samples": sum(1 for s in samples if s.is_verified),
        "is_frozen": dataset.is_frozen,
        "created_at": dataset.created_at.isoformat(),
        "samples": sample_list
    }

@router.post("/datasets/{dataset_id}/samples")
async def upload_dataset_sample(
    dataset_id: str,
    file: UploadFile = File(...)
):
    """Uploads an authentic prescription or document sample to the dataset."""
    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Empty file uploaded")
    
    try:
        sample_res = training_studio_service.add_sample(
            dataset_id=dataset_id,
            image_bytes=contents,
            filename=file.filename or "sample.png"
        )
        return sample_res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/datasets/{dataset_id}/splits")
def generate_dataset_splits(dataset_id: str):
    """Partitions dataset samples into train/validation/test splits."""
    try:
        counts = training_studio_service.generate_splits(dataset_id)
        return {"success": True, "splits": counts}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# -------------------------------------------------------------
# Annotation Endpoints
# -------------------------------------------------------------
@router.post("/samples/{sample_id}/annotations")
def add_sample_annotation(sample_id: str, payload: CreateAnnotationRequest):
    """Saves human-verified line or word ground truth with bounding box coordinates."""
    try:
        ann = training_studio_service.add_annotation(
            sample_id=sample_id,
            bbox_x=payload.bbox_x,
            bbox_y=payload.bbox_y,
            bbox_w=payload.bbox_w,
            bbox_h=payload.bbox_h,
            ground_truth=payload.ground_truth,
            language=payload.language,
            is_medicine_name=payload.is_medicine_name,
            is_dosage=payload.is_dosage,
            is_unreadable=payload.is_unreadable
        )
        return ann
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/samples/{sample_id}/annotations")
def get_sample_annotations(sample_id: str, db: Session = Depends(get_db)):
    anns = db.query(DatasetAnnotation).filter(DatasetAnnotation.sample_id == sample_id).all()
    return [
        {
            "id": a.id,
            "sample_id": a.sample_id,
            "bbox": [a.bbox_x, a.bbox_y, a.bbox_w, a.bbox_h],
            "ground_truth": a.ground_truth_transcription,
            "language": a.language,
            "is_medicine_name": a.is_medicine_name,
            "is_dosage": a.is_dosage,
            "is_unreadable": a.is_unreadable,
            "verified_by": a.verified_by
        }
        for a in anns
    ]

# -------------------------------------------------------------
# Training Jobs & Monitor Endpoints
# -------------------------------------------------------------
@router.post("/jobs")
async def start_training_job(payload: StartTrainingJobRequest):
    """Starts model fine-tuning job on the backend."""
    try:
        res = await training_studio_service.start_training_job(
            dataset_id=payload.dataset_id,
            model_type=payload.model_type,
            total_epochs=payload.total_epochs,
            batch_size=payload.batch_size,
            learning_rate=payload.learning_rate
        )
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/jobs/{job_id}")
def get_training_job_status(job_id: str, db: Session = Depends(get_db)):
    """Returns real-time telemetry for the Training Monitor."""
    job = db.query(TrainingJob).filter(TrainingJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Training job not found")

    return {
        "id": job.id,
        "dataset_id": job.dataset_id,
        "model_type": job.model_type,
        "status": job.status,
        "current_epoch": job.current_epoch,
        "total_epochs": job.total_epochs,
        "batch_size": job.batch_size,
        "device": job.device,
        "train_loss": job.train_loss,
        "val_loss": job.val_loss,
        "cer": job.cer,
        "wer": job.wer,
        "exact_match_accuracy": job.exact_match_accuracy,
        "medicine_name_accuracy": job.medicine_name_accuracy,
        "dosage_accuracy": job.dosage_accuracy,
        "checkpoints_saved": job.checkpoints_saved or [],
        "training_logs": job.training_logs or [],
        "hardware_telemetry": job.hardware_telemetry or {},
        "created_at": job.created_at.isoformat()
    }

@router.post("/jobs/{job_id}/action")
def execute_job_action(job_id: str, payload: JobActionRequest):
    """Controls training job: pause, resume, cancel."""
    act = payload.action.lower()
    if act == "pause":
        training_studio_service.pause_job(job_id)
    elif act == "resume":
        training_studio_service.resume_job(job_id)
    elif act == "cancel":
        training_studio_service.cancel_job(job_id)
    return {"success": True, "job_id": job_id, "action": act}

@router.get("/jobs/{job_id}/eval")
def get_job_evaluation(job_id: str, db: Session = Depends(get_db)):
    """Computes and returns formal evaluation metrics on held-out test split."""
    job = db.query(TrainingJob).filter(TrainingJob.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Training job not found")

    report = training_studio_service.evaluate_job_on_test_split(job_id, job.dataset_id)
    return report
