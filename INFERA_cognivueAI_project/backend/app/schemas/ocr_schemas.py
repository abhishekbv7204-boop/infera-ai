from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union
from enum import Enum

class OCRRegionType(str, Enum):
    TEXT = "text"
    TABLE = "table"
    CELL = "cell"
    HEADER = "header"
    FOOTER = "footer"
    HANDWRITING = "handwriting"
    FORMULA = "formula"
    FIGURE = "figure"
    METRIC = "metric"
    MEDICATION = "medication"
    KEY_VALUE = "key_value"

class OCRRegion(BaseModel):
    text: str
    bounding_box: List[Any] = Field(
        ..., 
        description="Coordinates: [x, y, w, h] or [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]"
    )
    region_type: OCRRegionType = OCRRegionType.TEXT
    confidence: Optional[float] = Field(
        None, 
        ge=0.0, 
        le=1.0, 
        description="Confidence score if provided by model, null if unavailable. Never invented."
    )
    page_number: int = Field(default=1, ge=1)
    metadata: Optional[Dict[str, Any]] = None

class StandardizedOCRResponse(BaseModel):
    model_name: str
    document_type: str
    extracted_text: str
    regions: List[OCRRegion] = Field(default_factory=list)
    confidence: Optional[float] = Field(
        None, 
        ge=0.0, 
        le=1.0, 
        description="Overall extraction confidence, null if unavailable. Never invented."
    )
    processing_time: float = Field(..., description="Processing time in seconds")
    status: str = Field(..., description="'success', 'partial', 'failed', 'degraded'")
    error_message: Optional[str] = None
    structured_data: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None

class ModelInitializationStatus(str, Enum):
    UNLOADED = "unloaded"
    INITIALIZING = "initializing"
    READY = "ready"
    FAILED = "failed"
    DISABLED = "disabled"

class OCRModelInfo(BaseModel):
    model_id: str
    display_name: str
    engine_type: str
    status: ModelInitializationStatus
    is_available: bool
    is_enabled: bool
    device: str
    memory_footprint_mb: float = 0.0
    initialization_time_s: Optional[float] = None
    description: str

class OCRModelsStatusResponse(BaseModel):
    active_models: List[OCRModelInfo]
    default_routing_matrix: Dict[str, List[str]]
    total_loaded_models: int
