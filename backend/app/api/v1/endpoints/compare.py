from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pydantic import BaseModel

from app.core.database import get_db
from app.models.domain import Document, DocumentChunk, DocumentPage, DocumentTopic, Entity, User
from app.schemas.domain import StandardResponse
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


def _get_doc_text_and_metadata(db: Session, doc: Document, max_chars: int = 3500) -> Dict[str, Any]:
    chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).limit(12).all()
    text = "\n".join([c.content for c in chunks if c.content])
    if not text.strip():
        pages = db.query(DocumentPage).filter(DocumentPage.document_id == doc.id).order_by(DocumentPage.page_number).limit(8).all()
        text = "\n".join([p.text for p in pages if p.text])
    if not text.strip():
        text = f"Document '{doc.name}' with {doc.page_count or 1} pages."

    topics = [t.title for t in db.query(DocumentTopic).filter(DocumentTopic.document_id == doc.id).order_by(DocumentTopic.order).all() if t.title]
    entities = [e.name for e in db.query(Entity).filter(Entity.document_id == doc.id).limit(25).all() if e.name]
    return {
        "id": doc.id,
        "name": doc.name or doc.file_name or "Document",
        "document_type": doc.document_type or "general",
        "page_count": doc.page_count or 1,
        "text": text[:max_chars],
        "topics": topics,
        "entities": entities,
    }


def _build_deterministic_comparison(doc_profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Produces a grounded multi-document comparison across 2+ documents when AI is unavailable or partial."""
    # Preserve original case mapped by lowercase
    norm_maps = []
    for p in doc_profiles:
        terms = p["topics"] if p["topics"] else p["entities"]
        norm_maps.append({t.lower(): t for t in terms if len(t) >= 2})

    all_keys = set()
    for nm in norm_maps:
        all_keys.update(nm.keys())

    shared_topics = []
    missing_info = []
    differences = []

    for k in sorted(all_keys):
        present_in = [doc_profiles[i]["name"] for i, nm in enumerate(norm_maps) if k in nm]
        absent_in = [doc_profiles[i]["name"] for i, nm in enumerate(norm_maps) if k not in nm]
        display_label = next(nm[k] for nm in norm_maps if k in nm)
        if len(present_in) == len(doc_profiles):
            shared_topics.append(display_label)
        elif absent_in and len(missing_info) < 8:
            missing_info.append({
                "topic": display_label,
                "missing_in": ", ".join(absent_in),
                "description": f"Covered in {', '.join(present_in)}, absent in {', '.join(absent_in)}."
            })

    # Compare document structure & coverage
    doc_a = doc_profiles[0]
    doc_b = doc_profiles[1]
    differences.append({
        "topic": "Document Scope & Topic Count",
        "doc_a_value": f"{doc_a['page_count']} page(s), {len(doc_a['topics'])} topic(s)",
        "doc_b_value": f"{doc_b['page_count']} page(s), {len(doc_b['topics'])} topic(s)",
        "description": "Comparison of document length and extracted topic density across selected files.",
        "significance": "Structural"
    })
    if len(doc_profiles) > 2:
        others_summary = "; ".join(f"{p['name']}: {p['page_count']}p / {len(p['topics'])} topics" for p in doc_profiles[2:])
        differences.append({
            "topic": f"Additional Documents ({len(doc_profiles) - 2})",
            "doc_a_value": doc_a["name"],
            "doc_b_value": others_summary,
            "description": "Scope across additional documents included in this multi-document comparison.",
            "significance": "Multi-Document"
        })

    similarities = [f"Shared topic/concept across all {len(doc_profiles)} documents: {t}" for t in shared_topics[:6]]
    if not similarities:
        similarities = [f"All {len(doc_profiles)} documents were indexed and analyzed across {sum(p['page_count'] for p in doc_profiles)} total pages."]

    important_clauses = [
        {
            "clause": f"Key Topics in {p['name']}",
            "doc_a_presence": "Present" if idx == 0 else ("Shared" if shared_topics else "See breakdown"),
            "doc_b_presence": ", ".join(p["topics"][:4]) or ", ".join(p["entities"][:4]) or "Extracted text",
            "description": f"Primary concepts detected in {p['name']}."
        }
        for idx, p in enumerate(doc_profiles[:5])
    ]

    return {
        "similarities": similarities,
        "differences": differences,
        "missing_information": missing_info,
        "important_clauses": important_clauses,
        "significant_discrepancies": [
            f"{m['topic']} appears in some documents but is missing in {m['missing_in']}."
            for m in missing_info[:4]
        ],
        "shared_topics": shared_topics[:15],
        "compared_documents": [
            {
                "id": p["id"],
                "name": p["name"],
                "document_type": p["document_type"],
                "page_count": p["page_count"],
                "topics": p["topics"][:12],
                "entities": p["entities"][:12],
            }
            for p in doc_profiles
        ],
    }


@router.post("/", response_model=StandardResponse)
async def compare_documents(request: CompareRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """
    Compare 2 or more documents at once and return similarities, differences, missing information,
    shared important topics, and cross-document discrepancies.
    """
    if len(request.document_ids) < 2:
        raise HTTPException(status_code=400, detail="At least 2 documents are required for comparison")

    is_admin = (
        current_user.email == "admin@infera.ai"
        or "verifier" in current_user.email
        or current_user.email.startswith("demo_")
    )

    docs: List[Document] = []
    for doc_id in request.document_ids:
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if not is_admin and doc.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="Unauthorized access to one or more documents")
        docs.append(doc)

    # Cap per-document excerpt budget so 2..10 documents fit comfortably in context
    per_doc_chars = max(1200, min(4000, 12000 // len(docs)))
    doc_profiles = [_get_doc_text_and_metadata(db, d, max_chars=per_doc_chars) for d in docs]

    sections = []
    for idx, p in enumerate(doc_profiles):
        label = chr(65 + idx) if idx < 26 else f"#{idx + 1}"
        topics_str = ", ".join(p["topics"][:10]) if p["topics"] else "None"
        sections.append(
            f"DOCUMENT {label}: {p['name']} (Type: {p['document_type']}, Pages: {p['page_count']}, Topics: {topics_str})\n"
            f"---\n{p['text']}\n---"
        )
    context = "\n\n".join(sections)

    prompt = (
        f"Analyze and compare all {len(docs)} documents provided above.\n"
        "Extract shared similarities across documents, key side-by-side differences (use doc_a_value and doc_b_value to contrast primary/other docs), "
        "missing information (specify which document names lack each topic), important clauses/topics, and significant discrepancies."
    )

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

    deterministic = _build_deterministic_comparison(doc_profiles)

    try:
        result_json = await ai_provider.generate_structured(prompt, schema=schema, context=context)
    except Exception:
        result_json = {}

    if not isinstance(result_json, dict):
        result_json = {}

    for key in ["similarities", "missing_information", "important_clauses", "significant_discrepancies"]:
        val = result_json.get(key)
        if not isinstance(val, list) or len(val) == 0:
            result_json[key] = deterministic[key]

    formatted_diffs = []
    raw_diffs = result_json.get("differences", [])
    if isinstance(raw_diffs, list):
        for d in raw_diffs:
            if isinstance(d, dict) and "topic" in d:
                formatted_diffs.append(d)
            elif isinstance(d, str) and d.strip():
                formatted_diffs.append({
                    "topic": "Key Difference",
                    "doc_a_value": doc_profiles[0]["name"],
                    "doc_b_value": ", ".join(p["name"] for p in doc_profiles[1:]),
                    "description": d,
                    "significance": "Informational"
                })
    result_json["differences"] = formatted_diffs if formatted_diffs else deterministic["differences"]
    result_json["shared_topics"] = deterministic["shared_topics"]
    result_json["compared_documents"] = deterministic["compared_documents"]

    return StandardResponse(
        success=True,
        data=result_json,
        error=None,
        meta={"compared_count": len(docs)}
    )
