from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Infera API",
    description="Universal Multimodal Intelligence Platform API",
    version="1.0.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.api.v1.endpoints import documents, collections, query, compare, extract, auth, conversations, ollama, ocr, research, videos, topics, images, training
from app.core.database import engine
from app.models.domain import Base

# Create tables automatically for SQLite local dev
Base.metadata.create_all(bind=engine)

# Auto migration check for SQLite columns
with engine.connect() as conn:
    try:
        from sqlalchemy import text
        conn.execute(text("ALTER TABLE documents ADD COLUMN error_message TEXT;"))
        conn.commit()
    except Exception:
        pass
    try:
        from sqlalchemy import text
        conn.execute(text("ALTER TABLE documents ADD COLUMN collection_id TEXT;"))
        conn.commit()
    except Exception:
        pass
    for col, col_type in [
        ("document_type", "TEXT"),
        ("quality_score", "REAL"),
        ("image_width", "INTEGER"),
        ("image_height", "INTEGER"),
        ("quality_details", "JSON"),
        ("preprocessing_details", "JSON"),
        ("analysis_report", "JSON"),
    ]:
        try:
            from sqlalchemy import text
            conn.execute(text(f"ALTER TABLE documents ADD COLUMN {col} {col_type};"))
            conn.commit()
        except Exception:
            pass
    try:
        from sqlalchemy import text
        conn.execute(text("ALTER TABLE messages ADD COLUMN attachments JSON;"))
        conn.commit()
    except Exception:
        pass
    try:
        from sqlalchemy import text
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS conversation_documents (
                conversation_id VARCHAR NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                document_id VARCHAR NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
                PRIMARY KEY (conversation_id, document_id)
            );
        """))
        conn.commit()
    except Exception:
        pass

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(documents.router, prefix="/api/v1/documents", tags=["documents"])
app.include_router(collections.router, prefix="/api/v1/collections", tags=["collections"])
app.include_router(query.router, prefix="/api/v1/query", tags=["query"])
app.include_router(compare.router, prefix="/api/v1/compare", tags=["compare"])
app.include_router(extract.router, prefix="/api/v1/extract", tags=["extract"])
app.include_router(conversations.router, prefix="/api/v1/conversations", tags=["conversations"])
app.include_router(ollama.router, prefix="/api/v1/ollama", tags=["ollama"])
app.include_router(ocr.router, prefix="/api/v1/ocr", tags=["ocr"])
app.include_router(research.router, prefix="/api/v1/research", tags=["research"])
app.include_router(videos.router, prefix="/api/v1/videos", tags=["videos"])
app.include_router(topics.router, prefix="/api/v1", tags=["topics"])
app.include_router(images.router, prefix="/api/v1/images", tags=["images"])
app.include_router(training.router, prefix="/api/v1/training", tags=["training"])

# Auto-seed default demo admin account if missing or invalid
try:
    from app.core.database import SessionLocal
    from app.models.domain import User
    from app.core.security import get_password_hash, verify_password
    with SessionLocal() as db_session:
        admin_user = db_session.query(User).filter(User.email == "admin@infera.ai").first()
        if not admin_user:
            admin_user = User(
                email="admin@infera.ai",
                name="Infera Admin",
                hashed_password=get_password_hash("admin123")
            )
            db_session.add(admin_user)
            db_session.commit()
        elif not admin_user.hashed_password or not verify_password("admin123", str(admin_user.hashed_password)):
            db_session.query(User).filter(User.id == admin_user.id).update(
                {"hashed_password": get_password_hash("admin123")},
                synchronize_session=False,
            )
            db_session.commit()

        # Recover any documents left stuck in intermediate pipeline states after an unexpected server restart
        import sys
        if "pytest" not in sys.modules:
            from app.models.domain import Document, DocumentStatus
            db_session.query(Document).filter(
                Document.status.in_([
                    DocumentStatus.UPLOADING,
                    DocumentStatus.UPLOADED,
                    DocumentStatus.PROCESSING,
                    DocumentStatus.EXTRACTING_TEXT,
                    DocumentStatus.EXTRACTING_ENTITIES,
                    DocumentStatus.GENERATING_EMBEDDINGS,
                ])
            ).update(
                {
                    "status": DocumentStatus.FAILED,
                    "error_message": "Processing was interrupted by a server restart. Click Retry to re-run analysis.",
                },
                synchronize_session=False,
            )
            db_session.commit()
except Exception:
    pass

@app.get("/")
def read_root():
    return {"message": "Welcome to Infera API"}

@app.get("/api/v1/health")
def health_check():
    return {"status": "ok"}
