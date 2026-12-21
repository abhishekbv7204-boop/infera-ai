import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from app.core.database import SessionLocal
from app.models.domain import Document

db = SessionLocal()
docs = db.query(Document).order_by(Document.created_at.desc()).limit(5).all()
print(f"Total found: {len(docs)}")
for d in docs:
    print(f"ID: {d.id} | Name: {d.name} | Status: {d.status} | Err: {getattr(d, 'error_message', None)}")
db.close()
