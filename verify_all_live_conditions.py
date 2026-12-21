import requests
import json
import uuid
import time
import sys

BACKEND_URL = "http://127.0.0.1:8000"
FRONTEND_URL = "http://localhost:3001"

results = {
    "backend_health": False,
    "backend_root": False,
    "backend_openapi": False,
    "auth_register": False,
    "auth_login": False,
    "auth_me": False,
    "auth_unauthorized_rejected": False,
    "document_upload": False,
    "document_processing_ready": False,
    "document_retrieval": False,
    "conversation_create": False,
    "conversation_message_rag": False,
    "document_compare": False,
    "document_extract": False,
    "collections_crud": False,
    "ocr_regions": False,
    "visual_qa": False,
    "agent_council": False,
    "learning_studio": False,
    "youtube_research": False,
    "video_studio": False,
    "frontend_pages": {}
}

def log(msg, status="INFO"):
    print(f"[{status}] {msg}")

def test_backend_basics():
    log("Testing Backend Root & Health Check...")
    r = requests.get(f"{BACKEND_URL}/")
    assert r.status_code == 200, f"Root returned {r.status_code}"
    results["backend_root"] = True

    r = requests.get(f"{BACKEND_URL}/api/v1/health")
    assert r.status_code == 200 and r.json().get("status") == "ok", f"Health check returned {r.status_code}: {r.text}"
    results["backend_health"] = True

    r = requests.get(f"{BACKEND_URL}/openapi.json")
    assert r.status_code == 200, f"OpenAPI returned {r.status_code}"
    results["backend_openapi"] = True
    log("Backend basic endpoints passed!", "SUCCESS")

def test_auth_and_docs():
    log("Testing Authentication System...")
    unique_id = uuid.uuid4().hex[:8]
    email = f"live_test_{unique_id}@example.com"
    password = "SecurePassword123!"

    # 1. Register
    r = requests.post(f"{BACKEND_URL}/api/v1/auth/register", json={
        "email": email,
        "password": password,
        "name": "Live Test User"
    })
    assert r.status_code == 200, f"Register failed: {r.text}"
    results["auth_register"] = True

    # 2. Login
    r = requests.post(f"{BACKEND_URL}/api/v1/auth/login", json={
        "email": email,
        "password": password
    })
    assert r.status_code == 200, f"Login failed: {r.text}"
    token = r.json().get("access_token")
    assert token, "No access token in response"
    results["auth_login"] = True

    headers = {"Authorization": f"Bearer {token}"}

    # 3. /auth/me
    r = requests.get(f"{BACKEND_URL}/api/v1/auth/me", headers=headers)
    assert r.status_code == 200 and r.json().get("email") == email, f"Me endpoint failed: {r.text}"
    results["auth_me"] = True

    # 4. Unauthorized check
    r = requests.get(f"{BACKEND_URL}/api/v1/auth/me", headers={"Authorization": "Bearer invalid_token"})
    assert r.status_code == 401, f"Expected 401 for bad token, got {r.status_code}"
    results["auth_unauthorized_rejected"] = True
    log("Auth suite passed!", "SUCCESS")

    # 5. Document Upload
    log("Testing Document Upload & Processing Pipeline...")
    content = b"""CognivueAI System Specifications:
The project uses Next.js 16 for frontend and FastAPI for backend.
Security is enforced using JWT tokens with bcrypt hashing.
Document chunks are stored in SQLite/PostgreSQL with pgvector embeddings.
The system supports multimodal ingestion for PDFs, images, and text documents.
Contract Clause 1: Annual subscription rate is fixed at $1,200 per seat.
"""
    files = {"file": ("cognivue_specs.txt", content, "text/plain")}
    r = requests.post(f"{BACKEND_URL}/api/v1/documents/", headers=headers, files=files)
    assert r.status_code == 200, f"Upload failed: {r.text}"
    upload_data = r.json().get("data", {})
    doc_id = upload_data.get("id")
    assert doc_id, "No document id returned"
    results["document_upload"] = True
    log(f"Document uploaded with id: {doc_id}", "INFO")

    # Wait for processing
    ready = False
    for i in range(25):
        r = requests.get(f"{BACKEND_URL}/api/v1/documents/{doc_id}", headers=headers)
        if r.status_code == 200:
            doc = r.json()
            status = doc.get("status")
            if status == "READY":
                ready = True
                break
            elif status == "FAILED":
                raise Exception(f"Document processing failed: {doc.get('error_message')}")
        time.sleep(1)

    assert ready, "Document processing timed out"
    results["document_processing_ready"] = True
    results["document_retrieval"] = True
    log("Document processing status READY verified!", "SUCCESS")

    # 6. Conversation & RAG
    log("Testing Conversational AI / RAG pipeline...")
    r = requests.post(f"{BACKEND_URL}/api/v1/conversations/", headers=headers, json={
        "title": "Specs Conversation",
        "document_id": doc_id
    })
    assert r.status_code == 200, f"Create conversation failed: {r.text}"
    conv_id = r.json().get("id")
    results["conversation_create"] = True

    r = requests.post(f"{BACKEND_URL}/api/v1/conversations/{conv_id}/messages", headers=headers, json={
        "content": "What is the annual subscription rate in Contract Clause 1?"
    })
    assert r.status_code == 200, f"Ask question failed: {r.text}"
    msg_data = r.json()
    assert "answer" in msg_data, "No answer returned"
    results["conversation_message_rag"] = True
    log(f"RAG Response: {msg_data.get('answer')[:120]}...", "SUCCESS")

    # 7. Document Comparison
    log("Testing Document Compare Endpoint...")
    # upload second doc
    doc2_content = b"""CognivueAI System Alternative Specs:
Contract Clause 1: Annual subscription rate is discounted to $999 per seat.
The project frontend runs on port 3001.
"""
    files2 = {"file": ("alt_specs.txt", doc2_content, "text/plain")}
    r2 = requests.post(f"{BACKEND_URL}/api/v1/documents/", headers=headers, files=files2)
    doc2_id = r2.json()["data"]["id"]

    for _ in range(20):
        r = requests.get(f"{BACKEND_URL}/api/v1/documents/{doc2_id}", headers=headers)
        if r.status_code == 200 and r.json().get("status") == "READY":
            break
        time.sleep(1)

    r_comp = requests.post(f"{BACKEND_URL}/api/v1/compare/", headers=headers, json={
        "document_ids": [doc_id, doc2_id]
    })
    assert r_comp.status_code == 200, f"Compare failed: {r_comp.text}"
    results["document_compare"] = True
    log("Document comparison endpoint returned 200 OK", "SUCCESS")

    # 8. Document Extraction
    log("Testing Document Extraction Endpoint...")
    r_ext = requests.post(f"{BACKEND_URL}/api/v1/extract/", headers=headers, json={
        "document_id": doc_id,
        "fields": [
            {"name": "frontend", "description": "The frontend technology used", "type": "string"},
            {"name": "backend", "description": "The backend framework used", "type": "string"}
        ]
    })
    assert r_ext.status_code == 200, f"Extract failed: {r_ext.text}"
    results["document_extract"] = True
    log("Document extraction endpoint returned 200 OK", "SUCCESS")

    # 9. Collections
    log("Testing Collections CRUD...")
    r_col = requests.post(f"{BACKEND_URL}/api/v1/collections/", headers=headers, json={
        "name": f"Test Collection {unique_id}",
        "description": "A collection for live verification"
    })
    assert r_col.status_code == 200, f"Create collection failed: {r_col.text}"
    col_id = r_col.json()["data"]["id"]

    r_col_list = requests.get(f"{BACKEND_URL}/api/v1/collections/", headers=headers)
    assert r_col_list.status_code == 200 and any(c.get("id") == col_id for c in r_col_list.json().get("data", [])), "Collection not in list"
    results["collections_crud"] = True
    log("Collections endpoints verified!", "SUCCESS")

    # 10. Spatial OCR Regions & Visual QA
    log("Testing OCR Regions & Visual QA...")
    r_ocr = requests.get(f"{BACKEND_URL}/api/v1/ocr/documents/{doc_id}/regions", headers=headers)
    assert r_ocr.status_code == 200, f"OCR regions failed: {r_ocr.text}"
    results["ocr_regions"] = True

    r_vqa = requests.post(f"{BACKEND_URL}/api/v1/ocr/documents/{doc_id}/ask", headers=headers, json={
        "question": "What is the subscription rate listed?",
        "page_number": 1
    })
    assert r_vqa.status_code == 200, f"Visual QA failed: {r_vqa.text}"
    results["visual_qa"] = True
    log("OCR regions and Visual QA endpoints verified!", "SUCCESS")

    # 11. 3-Agent Council Deliberation
    log("Testing 3-Agent Council Debate...")
    r_council = requests.post(f"{BACKEND_URL}/api/v1/ollama/debate", headers=headers, json={
        "document_title": "Cognivue Specifications",
        "text": "Annual subscription rate is fixed at $1,200 per seat. Compliant with SOC2."
    })
    assert r_council.status_code == 200, f"Council debate failed: {r_council.text}"
    results["agent_council"] = True
    log(f"Council verdict: {r_council.json().get('verdict', 'COMPLETED')}", "SUCCESS")

    # 12. Learning Studio
    log("Testing Learning Studio Generation...")
    r_learn = requests.post(f"{BACKEND_URL}/api/v1/learning/create", headers=headers, json={
        "document_id": doc_id,
        "topic_hint": "Subscription and Security",
        "difficulty": "intermediate"
    })
    assert r_learn.status_code == 200, f"Learning create failed: {r_learn.text}"
    results["learning_studio"] = True
    log("Learning Studio session generated!", "SUCCESS")

    # 13. YouTube Research Engine
    log("Testing YouTube Research Engine...")
    r_yt = requests.get(f"{BACKEND_URL}/api/v1/research/videos", headers=headers, params={
        "topic": "Document Intelligence RAG",
        "max_results": 3
    })
    assert r_yt.status_code == 200, f"YouTube research failed: {r_yt.text}"
    results["youtube_research"] = True
    log(f"YouTube returned {len(r_yt.json())} recommendations", "SUCCESS")

    # 14. Video Studio Pipeline
    log("Testing Video Studio Job Creation...")
    r_vid = requests.post(f"{BACKEND_URL}/api/v1/videos/create", headers=headers, json={
        "topic": "Cognivue Architecture Overview",
        "document_id": doc_id,
        "requested_duration": 60,
        "visual_style": "cosmic_dark"
    })
    assert r_vid.status_code == 200, f"Video job create failed: {r_vid.text}"
    results["video_studio"] = True
    log(f"Video job started: {r_vid.json().get('id')}", "SUCCESS")

def test_frontend_routes():
    log("Testing Frontend Pages via HTTP...")
    routes = [
        "/",
        "/login",
        "/signup",
        "/dashboard",
        "/documents",
        "/documents/upload",
        "/compare",
        "/collections",
        "/knowledge",
        "/settings",
        "/learn",
        "/research",
        "/videos"
    ]
    all_ok = True
    for route in routes:
        url = f"{FRONTEND_URL}{route}"
        try:
            r = requests.get(url, timeout=10)
            status = r.status_code
            results["frontend_pages"][route] = {
                "status_code": status,
                "ok": status in [200, 307, 308]
            }
            log(f"Page {route} -> HTTP {status}", "SUCCESS" if status in [200, 307, 308] else "WARN")
            if status not in [200, 307, 308]:
                all_ok = False
        except Exception as e:
            results["frontend_pages"][route] = {"error": str(e), "ok": False}
            log(f"Page {route} -> Error: {e}", "ERROR")
            all_ok = False

if __name__ == "__main__":
    try:
        test_backend_basics()
        test_auth_and_docs()
        test_frontend_routes()
        print("\n=== SUMMARY OF LIVE VERIFICATION ===")
        print(json.dumps(results, indent=2))
        sys.exit(0)
    except Exception as e:
        print(f"\n[FATAL ERROR] {e}")
        import traceback
        traceback.print_exc()
        print(json.dumps(results, indent=2))
        sys.exit(1)
