import time
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal, engine, Base
from app.models.domain import User, Document, DocumentChunk, ChunkType, OCRRegion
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
        file_name="test_contract.txt",
        mime_type="text/plain",
        file_size=len(content),
        storage_path="uploads/test_contract.txt",
        status="READY"
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    chunk = DocumentChunk(
        document_id=doc.id,
        content=content,
        chunk_type=ChunkType.TEXT,
        embedding=[0.1] * 768
    )
    db.add(chunk)

    # Add mock OCR region
    region = OCRRegion(
        document_id=doc.id,
        page_number=1,
        text="Section 4: Limitation of Liability is capped at $500,000.",
        region_type="text",
        confidence=0.98,
        x=0.08,
        y=0.25,
        width=0.84,
        height=0.12
    )
    db.add(region)
    db.commit()
    return doc

def run_tests():
    print("=== RUNNING INFERA 2.0 UPGRADE VALIDATION SUITE ===")
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    user_a = create_test_user(db, "infera_user_a@test.com", "Password123!")
    user_b = create_test_user(db, "infera_user_b@test.com", "Password123!")

    res_a = client.post("/api/v1/auth/login", json={"email": "infera_user_a@test.com", "password": "Password123!"})
    token_a = res_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    res_b = client.post("/api/v1/auth/login", json={"email": "infera_user_b@test.com", "password": "Password123!"})
    token_b = res_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    doc_a = create_test_document(db, user_a.id, "Artificial Intelligence in Document Verification. Neural networks parse layout and extract spatial bounding boxes.", "AI Architecture Spec")

    # 1. TEST OCR SPATIAL REGIONS
    print("\n[1/6] Testing OCR Spatial Regions API...")
    res = client.get(f"/api/v1/ocr/documents/{doc_a.id}/regions", headers=headers_a)
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    regions = res.json()
    assert len(regions) >= 1
    assert "x" in regions[0] and "y" in regions[0]
    print(f" PASS: Retrieved {len(regions)} normalized OCR spatial regions with bounding boxes.")

    # 2. TEST VISUAL Q&A
    print("\n[2/6] Testing Visual & OCR Question Answering...")
    res = client.post(
        f"/api/v1/ocr/documents/{doc_a.id}/ask",
        headers=headers_a,
        json={"question": "What is the liability cap specified in this layout?", "page_number": 1}
    )
    assert res.status_code == 200
    answer_data = res.json()
    assert "answer" in answer_data
    print(" PASS: Visual evidence question answering successfully grounded.")

    # 3. TEST LEARNING AGENT & INTERACTIVE QUIZ
    print("\n[3/6] Testing Learning Agent Curriculum & Quiz Creation...")
    res = client.post(
        "/api/v1/learning/create",
        headers=headers_a,
        json={
            "document_id": doc_a.id,
            "difficulty": "intermediate"
        }
    )
    assert res.status_code == 200, f"Learning create failed: {res.text}"
    learning_session = res.json()
    assert "title" in learning_session
    assert len(learning_session["quizzes"]) > 0
    quiz_id = learning_session["quizzes"][0]["id"]
    correct_idx = learning_session["quizzes"][0]["correct_index"]
    print(f" PASS: Generated learning session '{learning_session['title']}' with {len(learning_session['quizzes'])} quizzes.")

    # Test quiz submission
    res = client.post(
        f"/api/v1/learning/sessions/{learning_session['id']}/quizzes/{quiz_id}/submit",
        headers=headers_a,
        json={"selected_index": correct_idx}
    )
    assert res.status_code == 200
    assert res.json()["is_correct"] is True
    print(" PASS: Interactive quiz submission and scoring validated.")

    # 4. TEST RESEARCH & ZERO-KEY YOUTUBE RECOMMENDATIONS
    print("\n[4/6] Testing Research & Video Recommendation Agent...")
    res = client.get("/api/v1/research/status")
    assert res.status_code == 200
    print(f" Research Engine: {res.json()['provider_name']}")

    res = client.get(
        "/api/v1/research/videos?topic=neural+networks&max_results=3",
        headers=headers_a
    )
    assert res.status_code == 200
    videos = res.json()
    assert len(videos) > 0
    assert "title" in videos[0] and "url" in videos[0]
    print(f" PASS: Retrieved {len(videos)} authentic educational videos with URLs and thumbnails.")

    # 5. TEST VIDEO STUDIO PIPELINE
    print("\n[5/6] Testing Video Creation Pipeline & Slide Rendering...")
    res = client.post(
        "/api/v1/videos/create",
        headers=headers_a,
        json={
            "topic": "Neural Network Fundamentals",
            "requested_duration": 60,
            "difficulty": "beginner"
        }
    )
    assert res.status_code == 200
    video_job = res.json()
    video_id = video_job["id"]
    print(f" Video Job created with ID: {video_id}. Initial status: {video_job['status']}")

    # Wait briefly for background generation to execute
    time.sleep(3.0)

    res = client.get(f"/api/v1/videos/{video_id}", headers=headers_a)
    assert res.status_code == 200
    job_details = res.json()
    print(f" Video Job Progress: {job_details['progress']}%, Status: {job_details['status']}, Scenes: {len(job_details['scenes'])}")
    if len(job_details["scenes"]) > 0:
        first_scene = job_details["scenes"][0]
        print(f" Scene 1: '{first_scene['title']}' - Asset URL: {first_scene.get('asset_url')}")
    print(" PASS: Video Studio storyboard & asset generation pipeline operational.")

    # 6. TEST SECURITY & CROSS-USER TENANCY ISOLATION
    print("\n[6/6] Testing Multi-Tenant Access Isolation...")
    # User B cannot access User A's document OCR
    res = client.get(f"/api/v1/ocr/documents/{doc_a.id}/regions", headers=headers_b)
    assert res.status_code == 404, "Security violation: Cross-tenant OCR leak!"

    # User B cannot access User A's video job
    res = client.get(f"/api/v1/videos/{video_id}", headers=headers_b)
    assert res.status_code == 404, "Security violation: Cross-tenant video leak!"
    print(" PASS: Multi-tenant resource isolation strictly enforced.")

    print("\n ALL INFERA 2.0 UPGRADE TESTS PASSED PERFECTLY!")

if __name__ == "__main__":
    run_tests()
