from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from app.core.database import get_db
from app.models.domain import Document, DocumentChunk, DocumentPage, OCRRegion, User
from app.schemas.domain import StandardResponse
from app.ai.provider import get_ai_provider
from app.api.deps import get_current_user
from app.services.structured_extraction_service import StructuredExtractionService
from app.services.table_extraction_service import TableExtractionService
from app.knowledge.extractor import KnowledgeExtractor

router = APIRouter()
ai_provider = get_ai_provider()
structured_service = StructuredExtractionService()
table_service = TableExtractionService()
knowledge_extractor = KnowledgeExtractor()


class ExtractionField(BaseModel):
    name: str
    description: str
    type: str  # string, number, array, boolean


class ExtractRequest(BaseModel):
    document_id: str
    fields: List[ExtractionField]


class SchemaExtractRequest(BaseModel):
    document_id: Optional[str] = None
    text: Optional[str] = None
    preset: Optional[str] = None  # 'invoice', 'medical_prescription', 'medical_report', 'handwritten_notes', 'receipt'
    custom_schema: Optional[Dict[str, Any]] = None


class TableExtractRequest(BaseModel):
    document_id: Optional[str] = None
    page_number: Optional[int] = None
    output_format: Optional[str] = "json"  # "json", "csv", "markdown"


class EntityExtractRequest(BaseModel):
    document_id: Optional[str] = None
    text: Optional[str] = None
    page_number: Optional[int] = None


def _get_document_text(db: Session, document_id: str) -> str:
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
    full_text = " ".join([c.content for c in chunks if c.content])
    if not full_text.strip():
        pages = db.query(DocumentPage).filter(DocumentPage.document_id == document_id).order_by(DocumentPage.page_number).all()
        full_text = " ".join([p.text for p in pages if p.text])
    return full_text


@router.post("/", response_model=StandardResponse)
async def extract_structured_data(
    request: ExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Extract structured data from a document based on user-defined fields (Legacy backward compatible).
    """
    doc = db.query(Document).filter(Document.id == request.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    properties = {}
    for field in request.fields:
        properties[field.name] = {
            "type": field.type,
            "description": field.description
        }

    schema = {
        "type": "object",
        "properties": properties
    }

    full_text = _get_document_text(db, request.document_id)
    truncated_text = full_text[:30000] if len(full_text) > 30000 else full_text
    prompt = (
        f"You are a high-precision structured data extraction engine. Analyze the provided document text and extract the exact requested fields.\n"
        f"Document Name: {doc.name}\n"
        f"Conform strictly to the specified data types and field definitions."
    )

    result = await ai_provider.generate_structured(prompt, schema, context=truncated_text)

    return StandardResponse(
        success=True,
        data=result,
        error=None,
        meta={
            "document_id": doc.id,
            "document_name": doc.name,
            "fields_count": len(request.fields)
        }
    )


@router.post("/schema", response_model=StandardResponse)
async def extract_schema(
    request: SchemaExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    POST /api/v1/extract/schema
    Extracts structured fields matching either a certified preset schema
    (invoice, medical_prescription, medical_report, handwritten_notes, receipt)
    or a user-supplied custom JSON schema.
    Strict zero-hallucination policy.
    """
    text = request.text
    doc_name = "Direct Input"

    if request.document_id:
        doc = db.query(Document).filter(Document.id == request.document_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document '{request.document_id}' not found")
        doc_name = doc.name or doc.file_name or "Document"
        if not text:
            text = _get_document_text(db, request.document_id)

    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="No readable text available for structured schema extraction")

    if request.preset:
        extracted_data = await structured_service.extract_with_preset_schema(
            text=text,
            preset_name=request.preset,
            document_name=doc_name
        )
        schema_used = request.preset
    elif request.custom_schema:
        extracted_data = await structured_service.extract_with_custom_schema(
            text=text,
            schema=request.custom_schema,
            document_name=doc_name
        )
        schema_used = "custom_schema"
    else:
        # Auto-extract based on document classification if document_id is present
        doc_type = "general_text"
        if request.document_id:
            doc = db.query(Document).filter(Document.id == request.document_id).first()
            if doc and doc.document_type:
                doc_type = doc.document_type

        extracted_data = await structured_service.auto_extract(text, doc_type, doc_name)
        schema_used = f"auto_{doc_type}"

    return StandardResponse(
        success=True,
        data=extracted_data,
        error=None,
        meta={
            "document_id": request.document_id,
            "schema_used": schema_used,
            "character_count": len(text)
        }
    )


@router.post("/tables", response_model=StandardResponse)
async def extract_tables_endpoint(
    request: TableExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    POST /api/v1/extract/tables
    Extracts structured tables with row/column cells, headers, and bounding boxes.
    Outputs table contents in JSON records, CSV, or Markdown.
    """
    if not request.document_id:
        raise HTTPException(status_code=400, detail="document_id is required")

    doc = db.query(Document).filter(Document.id == request.document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{request.document_id}' not found")

    storage_path = str(doc.storage_path)
    extracted = table_service.extract_tables(storage_path, mime_type=str(doc.mime_type))

    # Filter by page if requested
    if request.page_number:
        extracted = [t for t in extracted if t.page_number == request.page_number]

    # Convert to response dicts
    tables_result = [t.to_dict() for t in extracted]

    return StandardResponse(
        success=True,
        data={
            "document_id": doc.id,
            "document_name": doc.name,
            "tables_count": len(tables_result),
            "tables": tables_result
        },
        error=None,
        meta={
            "output_format": request.output_format,
            "page_filter": request.page_number
        }
    )


@router.post("/entities", response_model=StandardResponse)
async def extract_entities_endpoint(
    request: EntityExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    POST /api/v1/extract/entities
    Extracts domain entities (medical, technical, organizations, metrics)
    and relational assertions with explicit source citations.
    """
    text = request.text
    doc_id = request.document_id
    regions = []

    if doc_id:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        if not text:
            text = _get_document_text(db, doc_id)
        # Fetch OCR regions for source bounding box anchoring
        ocr_regs = db.query(OCRRegion).filter(OCRRegion.document_id == doc_id).all()
        regions = [{"id": r.id, "text": r.text, "x": r.x, "y": r.y, "width": r.width, "height": r.height} for r in ocr_regs]

    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="No readable text available for entity extraction")

    entities = await knowledge_extractor.extract_entities(
        text=text,
        document_id=doc_id,
        page_number=request.page_number or 1,
        regions=regions
    )

    relationships = await knowledge_extractor.extract_relationships(
        text=text,
        entities=entities,
        document_id=doc_id,
        page_number=request.page_number or 1
    )

    facts = await knowledge_extractor.extract_facts(
        text=text,
        document_id=doc_id,
        page_number=request.page_number or 1,
        regions=regions
    )

    metrics = await knowledge_extractor.extract_metrics(
        text=text,
        document_id=doc_id,
        page_number=request.page_number or 1
    )

    return StandardResponse(
        success=True,
        data={
            "document_id": doc_id,
            "entities_count": len(entities),
            "relationships_count": len(relationships),
            "facts_count": len(facts),
            "metrics_count": len(metrics),
            "entities": entities,
            "relationships": relationships,
            "facts": facts,
            "metrics": metrics
        },
        error=None,
        meta={"source_traceability_enabled": True}
    )


@router.get("/schemas/presets", response_model=StandardResponse)
def get_preset_schemas():
    """Returns all certified preset schemas for structured information extraction."""
    presets = structured_service.get_available_presets()
    schemas = {name: structured_service.get_preset_schema(name) for name in presets}
    return StandardResponse(
        success=True,
        data={"available_presets": presets, "schemas": schemas},
        error=None,
        meta={"count": len(presets)}
    )
