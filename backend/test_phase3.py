import time
import requests
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import Base, engine

# Ensure tables are created
Base.metadata.create_all(bind=engine)

client = TestClient(app)

def run_tests():
    print("Running Phase 3 tests...")
    
    # 1. Register User A
    import uuid
    user_a_email = f"userA_{uuid.uuid4()}@example.com"
    user_b_email = f"userB_{uuid.uuid4()}@example.com"
    
    print("Testing Registration...")
    res = client.post("/api/v1/auth/register", json={
        "email": user_a_email,
        "password": "password123",
        "name": "User A"
    })
    assert res.status_code == 200, f"Failed to register User A: {res.text}"
    user_a_id = res.json()["id"]
    print("PASS: Registration successful")
    
    # 2. Duplicate Registration
    res = client.post("/api/v1/auth/register", json={
        "email": user_a_email,
        "password": "password123"
    })
    assert res.status_code == 400, "Duplicate registration should fail"
    print("PASS: Duplicate registration blocked")
    
    # 3. Invalid Login
    print("Testing Invalid Login...")
    res = client.post("/api/v1/auth/login", json={
        "email": user_a_email,
        "password": "wrongpassword"
    })
    assert res.status_code == 400, "Invalid login should fail"
    print("PASS: Invalid login blocked")
    
    # 4. Valid Login
    print("Testing Login...")
    res = client.post("/api/v1/auth/login", json={
        "email": user_a_email,
        "password": "password123"
    })
    assert res.status_code == 200, "Valid login should succeed"
    token_a = res.json()["access_token"]
    print("PASS: Login successful")
    
    # 5. Test Protected Route (/auth/me)
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"})
    assert res.status_code == 200, "Should access /me with token"
    assert res.json()["email"] == user_a_email
    print("PASS: Protected route accessed")
    
    # 6. Test Document Ownership
    print("Testing Document Ownership...")
    res = client.post(
        "/api/v1/documents/",
        headers={"Authorization": f"Bearer {token_a}"},
        files={"file": ("test.txt", b"Hello", "text/plain")}
    )
    assert res.status_code == 200, f"Upload failed: {res.text}"
    doc_id = res.json()["data"]["id"]
    
    res = client.get(f"/api/v1/documents/{doc_id}", headers={"Authorization": f"Bearer {token_a}"})
    assert res.status_code == 200, "Should access own document"
    print("PASS: Document ownership verified")
    
    # 7. Register User B and test unauthorized access
    print("Testing Unauthorized Access...")
    client.post("/api/v1/auth/register", json={"email": user_b_email, "password": "password123"})
    res = client.post("/api/v1/auth/login", json={"email": user_b_email, "password": "password123"})
    token_b = res.json()["access_token"]
    
    res = client.get(f"/api/v1/documents/{doc_id}", headers={"Authorization": f"Bearer {token_b}"})
    assert res.status_code == 404, f"User B should not see User A's document. Status: {res.status_code}"
    print("PASS: Unauthorized document access blocked")
    
    # 8. Token expiration/invalid
    print("Testing Token Invalid...")
    res = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid_token"})
    assert res.status_code == 401, "Invalid token should be rejected"
    print("PASS: Invalid token rejected")
    
    print("All backend auth tests PASSED!")

if __name__ == "__main__":
    run_tests()
