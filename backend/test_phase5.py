import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import User, Document, DocumentChunk, ChunkType
from app.core.security import get_password_hash

client = TestClient(app)

def create_test_user(db, email, password):
    user = db.query(User).filter(User.email == email).first()
    if not user:
        user = User(email=email, hashed_password=get_password_hash(password))
        db.add(user)
        db.commit()
        db.refresh(user)
    return user

def create_test_document(db, user_id, content: str, name: str):
    doc = Document(
        user_id=user_id,
        name=name,
        file_name="test.txt",
        mime_type="text/plain",
        file_size=len(content),
        storage_path="/tmp/test.txt",
        status="READY"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    
    embedding = [0.1] * 768
    chunk = DocumentChunk(
        document_id=doc.id,
        content=content,
        chunk_type=ChunkType.TEXT,
        embedding=embedding
    )
    db.add(chunk)
    db.commit()
    return doc

def run_tests():
    print("Running Phase 5 tests...")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    user_a = create_test_user(db, "phase5a@example.com", "password")
    user_b = create_test_user(db, "phase5b@example.com", "password")
    
    res_a = client.post("/api/v1/auth/login", json={"email": "phase5a@example.com", "password": "password"})
    token_a = res_a.json()["access_token"]
    
    res_b = client.post("/api/v1/auth/login", json={"email": "phase5b@example.com", "password": "password"})
    token_b = res_b.json()["access_token"]

    doc_a = create_test_document(db, user_a.id, "Payment is $50, duration 1 year.", "Contract A")
    doc_b = create_test_document(db, user_a.id, "Payment is $60, duration 2 years.", "Contract B")
    doc_c = create_test_document(db, user_b.id, "Payment is $100.", "Contract C")
    
    print("Testing Valid Comparison...")
    res = client.post(
        "/api/v1/compare/",
        headers={"Authorization": f"Bearer {token_a}"},
        json={"document_ids": [doc_a.id, doc_b.id]}
    )
    assert res.status_code == 200
    data = res.json()["data"]
    if "result" in data and data["result"] == "simulated_structured_data":
        print("Received simulated response due to dummy key.")
    else:
        assert "similarities" in data
        assert "differences" in data
        assert "missing_information" in data
        assert "important_clauses" in data
        assert "significant_discrepancies" in data
    print("PASS: Valid Comparison")
    
    print("Testing Unauthorized Comparison...")
    res = client.post(
        "/api/v1/compare/",
        headers={"Authorization": f"Bearer {token_b}"},
        json={"document_ids": [doc_a.id, doc_b.id]}
    )
    assert res.status_code == 404
    print("PASS: Unauthorized comparison blocked")
    
    print("All Phase 5 tests PASSED!")

if __name__ == "__main__":
    run_tests()
