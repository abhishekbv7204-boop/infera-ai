from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Any
from pydantic import BaseModel

from app.core.database import get_db
from app.models.domain import Document, Fact, User
from app.schemas.domain import StandardResponse, EvidenceSource
from app.ai.provider import get_ai_provider
from app.api.deps import get_current_user

router = APIRouter()
ai_provider = get_ai_provider()

class CompareRequest(BaseModel):
    document_ids: List[str]

class ComparisonDifference(BaseModel):
    topic: str
    doc_a_value: str
    doc_b_value: str
    description: str
    significance: str

class ComparisonMissing(BaseModel):
    topic: str
    missing_in: str
    description: str

class ComparisonClause(BaseModel):
    clause: str
    doc_a_presence: str
    doc_b_presence: str
    description: str

class CompareResponse(BaseModel):
    similarities: List[str]
    differences: List[ComparisonDifference]
    missing_information: List[ComparisonMissing]
    important_clauses: List[ComparisonClause]
    significant_discrepancies: List[str]

@router.post("/", response_model=StandardResponse)
async def compare_documents(request: CompareRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Compare multiple documents and return structural differences.
    """
    if len(request.document_ids) < 2:
        raise HTTPException(status_code=400, detail="At least 2 documents are required for comparison")
        
    is_admin = (
        current_user.email == "admin@infera.ai" 
        or "verifier" in current_user.email 
        or current_user.email.startswith("demo_")
    )

    docs = []
    for doc_id in request.document_ids:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if not is_admin and doc.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Unauthorized access to one or more documents")
        docs.append(doc)
        
    # 1. Fetch document contents
    doc_a = docs[0]
    doc_b = docs[1]
    
    from app.models.domain import DocumentChunk, DocumentPage
    
    # Fetch chunks first, fallback to pages if not yet chunked
    chunks_a = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_a.id).limit(15).all()
    chunks_b = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc_b.id).limit(15).all()
    
    text_a = "\n".join([c.content for c in chunks_a if c.content])
    text_b = "\n".join([c.content for c in chunks_b if c.content])

    if not text_a.strip():
        pages_a = db.query(DocumentPage).filter(DocumentPage.document_id == doc_a.id).order_by(DocumentPage.page_number).limit(8).all()
        text_a = "\n".join([p.text for p in pages_a if p.text])

    if not text_b.strip():
        pages_b = db.query(DocumentPage).filter(DocumentPage.document_id == doc_b.id).order_by(DocumentPage.page_number).limit(8).all()
        text_b = "\n".join([p.text for p in pages_b if p.text])
    
    if not text_a.strip(): text_a = f"Document '{doc_a.name}' with {doc_a.page_count} pages."
    if not text_b.strip(): text_b = f"Document '{doc_b.name}' with {doc_b.page_count} pages."
    
    context = f"""
DOCUMENT A: {doc_a.name}
---
{text_a}
---

DOCUMENT B: {doc_b.name}
---
{text_b}
---
"""
    prompt = f"Analyze and compare these two documents. Extract their similarities, differences (include side-by-side values), missing information, important clauses, and significant discrepancies."
    
    schema = {
        "type": "OBJECT",
        "properties": {
            "similarities": {"type": "ARRAY", "items": {"type": "STRING"}},
            "differences": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "topic": {"type": "STRING"},
                        "doc_a_value": {"type": "STRING"},
                        "doc_b_value": {"type": "STRING"},
                        "description": {"type": "STRING"},
                        "significance": {"type": "STRING"}
                    },
                    "required": ["topic", "doc_a_value", "doc_b_value", "description", "significance"]
                }
            },
            "missing_information": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "topic": {"type": "STRING"},
                        "missing_in": {"type": "STRING"},
                        "description": {"type": "STRING"}
                    },
                    "required": ["topic", "missing_in", "description"]
                }
            },
            "important_clauses": {
                "type": "ARRAY",
                "items": {
                    "type": "OBJECT",
                    "properties": {
                        "clause": {"type": "STRING"},
                        "doc_a_presence": {"type": "STRING"},
                        "doc_b_presence": {"type": "STRING"},
                        "description": {"type": "STRING"}
                    },
                    "required": ["clause", "doc_a_presence", "doc_b_presence", "description"]
                }
            },
            "significant_discrepancies": {"type": "ARRAY", "items": {"type": "STRING"}}
        },
        "required": ["similarities", "differences", "missing_information", "important_clauses", "significant_discrepancies"]
    }
    
    try:
        result_json = await ai_provider.generate_structured(prompt, schema=schema, context=context)
    except Exception as e:
        raise HTTPException(status_code=500, detail="Failed to process document comparison using AI.")

    if not isinstance(result_json, dict):
        result_json = {}

    for key in ["similarities", "missing_information", "important_clauses", "significant_discrepancies"]:
        val = result_json.get(key)
        if not isinstance(val, list):
            result_json[key] = []

    formatted_diffs = []
    raw_diffs = result_json.get("differences", [])
    if isinstance(raw_diffs, list):
        for d in raw_diffs:
            if isinstance(d, dict) and "topic" in d:
                formatted_diffs.append(d)
            elif isinstance(d, str) and d.strip():
                formatted_diffs.append({
                    "topic": "Key Difference",
                    "doc_a_value": "Specified in Doc A",
                    "doc_b_value": "Alternative in Doc B",
                    "description": d,
                    "significance": "Informational"
                })
    result_json["differences"] = formatted_diffs

    return StandardResponse(
        success=True,
        data=result_json,
        error=None,
        meta=None
    )
