import time
import asyncio
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import Document, DocumentStatus

client = TestClient(app)

def run_tests():
    print("Running Phase 2 tests...")
    
    # Setup db for testing
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    # Create test user and login
    from app.models.domain import User
    from app.core.security import get_password_hash
    
    user = db.query(User).filter(User.email == "test2@example.com").first()
    if not user:
        user = User(email="test2@example.com", hashed_password=get_password_hash("password"))
        db.add(user)
        db.commit()
        
    res_login = client.post("/api/v1/auth/login", json={"email": "test2@example.com", "password": "password"})
    token = res_login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Test invalid file type
    print("Testing invalid file type...")
    res = client.post("/api/v1/documents/", headers=headers, files={"file": ("test.xyz", b"hello", "application/xyz")})
    assert res.json()["success"] == False
    assert "Unsupported file type" in res.json()["error"]["message"]
    print("PASS: Invalid file type rejected")

    # 3. Test corrupted file
    print("Testing corrupted file...")
    res = client.post("/api/v1/documents/", headers=headers, files={"file": ("corrupt.pdf", b"not a real pdf", "application/pdf")})
    assert res.json()["success"] == True
    doc_id = res.json()["data"]["id"]
    print(f"Uploaded corrupt file, id={doc_id}")
    
    for _ in range(10):
        db.expire_all()
        doc = db.query(Document).filter(Document.id == doc_id).first()
        if doc.status == DocumentStatus.FAILED:
            break
        time.sleep(1)
    
    doc = db.query(Document).filter(Document.id == doc_id).first()
    assert doc.status == DocumentStatus.FAILED, f"Status is {doc.status}, expected FAILED"
    print("PASS: Corrupted file gracefully failed processing")

    # 4. Test successful processing
    print("Testing successful processing...")
    res = client.post("/api/v1/documents/", headers=headers, files={"file": ("valid.txt", b"hello world", "text/plain")})
    assert res.json()["success"] == True
    doc_id2 = res.json()["data"]["id"]
    
    for _ in range(20):
        db.expire_all()
        doc2 = db.query(Document).filter(Document.id == doc_id2).first()
        if doc2.status == DocumentStatus.READY:
            break
        time.sleep(1)
    
    doc2 = db.query(Document).filter(Document.id == doc_id2).first()
    assert doc2.status == DocumentStatus.READY, f"Status is {doc2.status}, expected READY"
    print("PASS: Valid file processed successfully")

    # 5. Verify document list
    print("Verifying document list...")
    res = client.get("/api/v1/documents/", headers=headers)
    docs = res.json()
    found = any(d["id"] == doc_id2 for d in docs)
    assert found, "Processed document not found in list"
    print("PASS: Processed document found in list")
    
    print("All backend tests PASSED!")

if __name__ == "__main__":
    run_tests()
