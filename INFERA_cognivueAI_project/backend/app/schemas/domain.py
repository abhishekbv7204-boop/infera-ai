from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.domain import DocumentStatus, ChunkType

class DocumentBase(BaseModel):
    name: str
    file_name: str
    mime_type: str
    file_size: int
    language: Optional[str] = None
    collection_id: Optional[str] = None
    document_type: Optional[str] = "general_text_image"
    quality_score: Optional[float] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    quality_details: Optional[Dict[str, Any]] = None
    preprocessing_details: Optional[Dict[str, Any]] = None

class DocumentCreate(DocumentBase):
    pass

class DocumentClassificationUpdate(BaseModel):
    category: str

class DocumentResponse(DocumentBase):
    id: str
    user_id: str
    status: DocumentStatus
    error_message: Optional[str] = None
    page_count: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DocumentStatusResponse(BaseModel):
    document_id: str
    file_name: str
    status: DocumentStatus
    progress: int
    message: str
    error_message: Optional[str] = None
    created_at: datetime

class StandardResponse(BaseModel):
    success: bool
    data: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    meta: Optional[Dict[str, Any]] = None

class UploadResponse(BaseModel):
    success: bool
    data: Optional[DocumentResponse] = None
    error: Optional[Dict[str, Any]] = None
    meta: Optional[Dict[str, Any]] = None

class BatchUploadResponse(BaseModel):
    success: bool
    documents: List[DocumentResponse] = []
    errors: List[Dict[str, Any]] = []

class ChunkResponse(BaseModel):
    id: str
    document_id: str
    page_id: Optional[str] = None
    page_number: Optional[int] = None
    content: str
    chunk_type: ChunkType

    model_config = ConfigDict(from_attributes=True)

class EntityResponse(BaseModel):
    id: str
    name: str
    type: str
    description: Optional[str] = None
    metadata_: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

class PageResponse(BaseModel):
    id: str
    page_number: int
    text: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)

class DocumentDetailResponse(DocumentResponse):
    pages: List[PageResponse] = []
    chunks: List[ChunkResponse] = []
    entities: List[EntityResponse] = []

class QueryRequest(BaseModel):
    query: str
    document_ids: Optional[List[str]] = None
    collection_ids: Optional[List[str]] = None

class EvidenceSource(BaseModel):
    document_id: str
    document_name: str
    page: Optional[int] = None
    section: Optional[str] = None
    chunk_id: str
    chunk_content: str

class QueryResponse(BaseModel):
    answer: str
    evidence: List[EvidenceSource]
    status: str  # SUPPORTED, PARTIALLY_SUPPORTED, CONFLICTING, INSUFFICIENT_EVIDENCE
    suggested_chips: Optional[List[str]] = []

class ExploreConceptRequest(BaseModel):
    selected_text: str
    chunk_id: Optional[str] = None

class YouTubeVideoRecommendation(BaseModel):
    title: str
    channel: str
    duration: str
    thumbnail: str
    url: str

class WebResourceRecommendation(BaseModel):
    title: str
    domain: str
    snippet: str
    url: str

class ConceptCitation(BaseModel):
    page: int
    section: str

class ConceptAttribute(BaseModel):
    key: str
    value: str

class EvidenceQuote(BaseModel):
    quote: str
    page: int
    section: str

class ExploreConceptResponse(BaseModel):
    concept_title: str
    explanation: str
    risk_or_significance: str
    attributes: List[ConceptAttribute] = []
    citations: List[ConceptCitation] = []
    evidence_quotes: List[EvidenceQuote] = []
    status: str
    search_queries: List[str] = []
    youtube_recommendations: List[YouTubeVideoRecommendation] = []
    web_resources: List[WebResourceRecommendation] = []

