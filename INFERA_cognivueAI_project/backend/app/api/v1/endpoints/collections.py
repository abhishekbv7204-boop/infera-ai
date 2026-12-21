from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Any, Optional
import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict

from app.core.database import get_db
from app.models.domain import Collection, Document, User
from app.schemas.domain import StandardResponse, DocumentResponse
from app.api.deps import get_current_user

router = APIRouter()

class CollectionCreate(BaseModel):
    name: str
    description: Optional[str] = None

class CollectionUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None

class CollectionResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    documents_count: int = 0
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class CollectionDetailResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    documents_count: int = 0
    created_at: datetime
    documents: List[DocumentResponse] = []

    model_config = ConfigDict(from_attributes=True)


@router.post("/", response_model=StandardResponse)
def create_collection(collection: CollectionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_collection = Collection(
        user_id=current_user.id,
        name=collection.name,
        description=collection.description
    )
    db.add(db_collection)
    db.commit()
    db.refresh(db_collection)
    
    resp = CollectionResponse(
        id=db_collection.id,
        name=db_collection.name,
        description=db_collection.description,
        documents_count=0,
        created_at=db_collection.created_at
    )
    return StandardResponse(
        success=True,
        data=resp.model_dump(),
        error=None,
        meta=None
    )

@router.get("/", response_model=StandardResponse)
def get_collections(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    collections = db.query(Collection).filter(Collection.user_id == current_user.id).offset(skip).limit(limit).all()
    results = []
    for c in collections:
        doc_count = db.query(Document).filter(Document.collection_id == c.id, Document.user_id == current_user.id).count()
        results.append(CollectionResponse(
            id=c.id,
            name=c.name,
            description=c.description,
            documents_count=doc_count,
            created_at=c.created_at
        ).model_dump())

    return StandardResponse(
        success=True,
        data=results,
        error=None,
        meta=None
    )

@router.get("/{id}", response_model=StandardResponse)
def get_collection(id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    collection = db.query(Collection).filter(Collection.id == id, Collection.user_id == current_user.id).first()
    if not collection:
        raise HTTPException(status_code=404, detail="Collection not found")

    docs = db.query(Document).filter(Document.collection_id == id, Document.user_id == current_user.id).all()
    
    detail = CollectionDetailResponse(
        id=collection.id,
        name=collection.name,
        description=collection.description,
        documents_count=len(docs),
        created_at=collection.created_at,
        documents=[DocumentResponse.model_validate(d) for d in docs]
    )

    return StandardResponse(
        success=True,
        data=detail.model_dump(),
        error=None,
        meta=None
    )

@router.patch("/{id}", response_model=StandardResponse)
def update_collection(id: str, collection: CollectionUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_collection = db.query(Collection).filter(Collection.id == id, Collection.user_id == current_user.id).first()
    if not db_collection:
        raise HTTPException(status_code=404, detail="Collection not found")
        
    if collection.name is not None:
        setattr(db_collection, "name", collection.name)
    if collection.description is not None:
        setattr(db_collection, "description", collection.description)
        
    db.commit()
    db.refresh(db_collection)
    
    doc_count = db.query(Document).filter(Document.collection_id == id, Document.user_id == current_user.id).count()
    resp = CollectionResponse(
        id=db_collection.id,
        name=db_collection.name,
        description=db_collection.description,
        documents_count=doc_count,
        created_at=db_collection.created_at
    )
    return StandardResponse(
        success=True,
        data=resp.model_dump(),
        error=None,
        meta=None
    )

@router.delete("/{id}", response_model=StandardResponse)
def delete_collection(id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_collection = db.query(Collection).filter(Collection.id == id, Collection.user_id == current_user.id).first()
    if not db_collection:
        raise HTTPException(status_code=404, detail="Collection not found")
        
    # Unassign documents belonging to current user
    db.query(Document).filter(Document.collection_id == id, Document.user_id == current_user.id).update({"collection_id": None})
    db.delete(db_collection)
    db.commit()
    
    return StandardResponse(
        success=True,
        data=None,
        error=None,
        meta=None
    )

@router.post("/{id}/documents/{doc_id}", response_model=StandardResponse)
def add_document_to_collection(id: str, doc_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    collection = db.query(Collection).filter(Collection.id == id, Collection.user_id == current_user.id).first()
    if not collection:
        raise HTTPException(status_code=404, detail="Collection not found")

    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    setattr(doc, "collection_id", id)
    db.commit()

    return StandardResponse(
        success=True,
        data={"message": f"Document '{doc.name}' added to collection '{collection.name}'"},
        error=None,
        meta=None
    )

@router.delete("/{id}/documents/{doc_id}", response_model=StandardResponse)
def remove_document_from_collection(id: str, doc_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    doc = db.query(Document).filter(Document.id == doc_id, Document.user_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if getattr(doc, "collection_id", None) == id:
        setattr(doc, "collection_id", None)
        db.commit()

    return StandardResponse(
        success=True,
        data={"message": f"Document '{doc.name}' removed from collection"},
        error=None,
        meta=None
    )
