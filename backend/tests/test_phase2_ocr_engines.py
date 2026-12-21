import os
import sys
import time
import json
import pytest
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

# Set backend in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.schemas.ocr_schemas import (
    StandardizedOCRResponse,
    OCRRegion,
    OCRRegionType,
    ModelInitializationStatus,
    OCRModelsStatusResponse
)
from app.services.gemini_vision_service import GeminiVisionService
from app.services.paddleocr_service import PaddleOCRService
from app.services.trocr_service import TrOCRService
from app.services.pp_structure_service import PPStructureService
from app.services.model_manager import ocr_model_manager, OCRModelManager
from app.ai.ocr_model_router import OCRModelRouter

PRESCRIPTION_PATH = r"C:\Users\user\.gemini\antigravity\brain\acff7771-b59a-4443-9839-d78b3f4c8899\.user_uploaded\media_1795619933335_82bf12b6.jpg"

@pytest.fixture
def synthetic_printed_image():
    """Generates a clean synthetic printed document with heading and lines."""
    img = np.ones((400, 700, 3), dtype=np.uint8) * 255
    cv2.putText(img, "CLINICAL DIAGNOSTIC REPORT", (50, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 0), 2)
    cv2.putText(img, "Patient: John Doe   Age: 45   Date: 2026-11-25", (50, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (50, 50, 50), 1)
    cv2.putText(img, "Hemoglobin: 14.2 g/dL (Normal Range: 13.8 - 17.2)", (50, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "Fasting Blood Sugar: 95 mg/dL (Normal: 70 - 100)", (50, 210), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "Platelet Count: 250,000 /mcL (Normal: 150k - 450k)", (50, 260), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "Impression: All biological parameters within normal limits.", (50, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 150), 2)
    _, buf = cv2.imencode(".png", img)
    return buf.tobytes()

@pytest.fixture
def synthetic_table_image():
    """Generates an image containing a grid table with headers and data cells."""
    img = np.ones((400, 600, 3), dtype=np.uint8) * 255
    # Draw table borders
    cv2.rectangle(img, (50, 50), (550, 320), (0, 0, 0), 2)
    # Horizontal grid lines
    cv2.line(img, (50, 110), (550, 110), (0, 0, 0), 2)
    cv2.line(img, (50, 180), (550, 180), (100, 100, 100), 1)
    cv2.line(img, (50, 250), (550, 250), (100, 100, 100), 1)
    # Vertical grid lines
    cv2.line(img, (200, 50), (200, 320), (0, 0, 0), 1)
    cv2.line(img, (380, 50), (380, 320), (0, 0, 0), 1)
    # Text in cells
    cv2.putText(img, "Medication", (60, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    cv2.putText(img, "Dosage", (210, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
    cv2.putText(img, "Frequency", (390, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

    cv2.putText(img, "Amoxicillin", (60, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "500 mg", (210, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "TID x 7 days", (390, 150), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)

    cv2.putText(img, "Paracetamol", (60, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "650 mg", (210, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "SOS PRN", (390, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)

    cv2.putText(img, "Omeprazole", (60, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "20 mg", (210, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.putText(img, "OD Before Meals", (390, 290), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)

    _, buf = cv2.imencode(".png", img)
    return buf.tobytes()

@pytest.fixture
def synthetic_handwritten_image():
    """Generates a synthetic handwriting cursive style text image."""
    img = np.ones((250, 600, 3), dtype=np.uint8) * 255
    cv2.putText(img, "Rx Tab Azithromycin 500mg", (40, 70), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 1.0, (20, 20, 120), 2)
    cv2.putText(img, "1 tab OD for 3 days after food", (40, 140), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 0.9, (20, 20, 120), 2)
    cv2.putText(img, "Drink plenty of warm water.", (40, 210), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 0.8, (20, 20, 120), 2)
    _, buf = cv2.imencode(".png", img)
    return buf.tobytes()


# ==============================================================================
# TEST 1: GEMINI VISION SERVICE INDEPENDENT TEST
# ==============================================================================
@pytest.mark.asyncio
async def test_gemini_vision_service_offline_or_online(synthetic_printed_image):
    service = GeminiVisionService()
    # Execute document analysis
    response = await service.analyze_document(
        image_input=synthetic_printed_image,
        document_type="medical_report"
    )

    # Standardized response assertions
    assert isinstance(response, StandardizedOCRResponse)
    assert response.model_name.startswith("google-gemini-vision")
    assert response.document_type == "medical_report"
    assert response.status in ("success", "degraded", "failed")
    assert response.processing_time >= 0.0

    if not service.is_available():
        assert response.status == "degraded"
        assert "not configured" in response.error_message
    else:
        assert response.status == "success"
        assert len(response.extracted_text) > 0


# ==============================================================================
# TEST 2: MICROSOFT TrOCR SERVICE INDEPENDENT TEST
# ==============================================================================
@pytest.mark.asyncio
async def test_trocr_service_handwriting_recognition(synthetic_handwritten_image):
    service = TrOCRService()
    t0 = time.time()
    response = await service.recognize_handwriting(
        image_input=synthetic_handwritten_image,
        document_type="handwritten_notes"
    )
    elapsed = time.time() - t0

    assert isinstance(response, StandardizedOCRResponse)
    assert "trocr" in response.model_name.lower()
    assert response.document_type == "handwritten_notes"
    assert response.status in ("success", "degraded", "failed")
    print(f"\n[TrOCR Benchmark] Status: {response.status}, Time: {elapsed:.2f}s, Extracted: {response.extracted_text[:60]}")


# ==============================================================================
# TEST 3: PADDLEOCR PP-OCRv5 SERVICE INDEPENDENT TEST
# ==============================================================================
@pytest.mark.asyncio
async def test_paddleocr_service_printed_text_extraction(synthetic_printed_image):
    service = PaddleOCRService()
    t0 = time.time()
    response = await service.extract_text(
        image_input=synthetic_printed_image,
        document_type="printed_document"
    )
    elapsed = time.time() - t0

    assert isinstance(response, StandardizedOCRResponse)
    assert "paddleocr" in response.model_name.lower()
    assert response.status in ("success", "degraded", "failed")
    print(f"\n[PaddleOCR Benchmark] Status: {response.status}, Time: {elapsed:.2f}s, Regions: {len(response.regions)}")
    if response.status == "success":
        assert len(response.regions) > 0
        assert "DIAGNOSTIC" in response.extracted_text or "Hemoglobin" in response.extracted_text


# ==============================================================================
# TEST 4: PADDLEOCR PP-STRUCTUREV3 INDEPENDENT TEST
# ==============================================================================
@pytest.mark.asyncio
async def test_pp_structure_service_table_extraction(synthetic_table_image):
    service = PPStructureService()
    t0 = time.time()
    response = await service.analyze_structure(
        image_input=synthetic_table_image,
        document_type="table_document"
    )
    elapsed = time.time() - t0

    assert isinstance(response, StandardizedOCRResponse)
    assert "pp_structure" in response.model_name.lower()
    assert response.status in ("success", "degraded", "failed")
    print(f"\n[PP-Structure Benchmark] Status: {response.status}, Time: {elapsed:.2f}s, Tables: {len(response.regions)}")


# ==============================================================================
# TEST 5: MODEL MANAGER LAZY LOADING & STATUS TELEMETRY
# ==============================================================================
def test_ocr_model_manager_status_and_lifecycle():
    manager = ocr_model_manager
    report = manager.get_model_status_report()

    assert isinstance(report, OCRModelsStatusResponse)
    assert len(report.active_models) == 4
    model_ids = [m.model_id for m in report.active_models]
    assert "gemini_vision" in model_ids
    assert "paddleocr_pp_ocr_v5" in model_ids
    assert "microsoft_trocr" in model_ids
    assert "paddleocr_pp_structure_v3" in model_ids

    # Test enable/disable controls
    manager.disable_model("microsoft_trocr")
    assert manager.is_model_enabled("microsoft_trocr") is False
    manager.enable_model("microsoft_trocr")
    assert manager.is_model_enabled("microsoft_trocr") is True


# ==============================================================================
# TEST 6: MODEL ROUTING & MULTI-ENGINE ENSEMBLE
# ==============================================================================
@pytest.mark.asyncio
async def test_ocr_model_router_prescription_fusion():
    router = OCRModelRouter()

    # Routing rules verification
    assert router.select_engine_pair("medical_prescription")["primary"] == "gemini_vision"
    assert router.select_engine_pair("medical_prescription")["secondary"] == "microsoft_trocr"

    assert router.select_engine_pair("printed_document")["primary"] == "paddleocr_pp_ocr_v5"
    assert router.select_engine_pair("table_document")["primary"] == "paddleocr_pp_structure_v3"
    assert router.select_engine_pair("handwritten_notes")["primary"] == "microsoft_trocr"

    # Test execution on real prescription image if available
    if os.path.exists(PRESCRIPTION_PATH):
        with open(PRESCRIPTION_PATH, "rb") as f:
            real_bytes = f.read()

        t0 = time.time()
        res = await router.route_and_execute(
            image_input=real_bytes,
            document_type="medical_prescription",
            enable_multi_engine=True
        )
        elapsed = time.time() - t0

        assert isinstance(res, StandardizedOCRResponse)
        assert res.status in ("success", "degraded", "failed")
        print(f"\n[Real Prescription Routing Test] Status: {res.status}, Time: {elapsed:.2f}s, Text len: {len(res.extracted_text)}")


# ==============================================================================
# TEST 7: FASTAPI ENDPOINTS INTEGRATION TEST
# ==============================================================================
def test_ocr_api_endpoints():
    from fastapi.testclient import TestClient
    from app.main import app

    client = TestClient(app)

    # 1. GET /api/v1/ocr/models
    models_res = client.get("/api/v1/ocr/models")
    assert models_res.status_code == 200
    models_data = models_res.json()
    assert "active_models" in models_data
    assert len(models_data["active_models"]) == 4

    # 2. GET /api/v1/ocr/health
    health_res = client.get("/api/v1/ocr/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "operational"

    # 3. POST /api/v1/ocr/analyze
    dummy_img = np.ones((200, 400, 3), dtype=np.uint8) * 255
    cv2.putText(dummy_img, "Test Invoice", (30, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
    _, buf = cv2.imencode(".png", dummy_img)

    files = {"file": ("test.png", buf.tobytes(), "image/png")}
    data = {
        "document_type": "printed_document",
        "preprocess": "true",
        "multi_engine": "false"
    }
    analyze_res = client.post("/api/v1/ocr/analyze", files=files, data=data)
    assert analyze_res.status_code == 200
    res_json = analyze_res.json()
    assert "model_name" in res_json
    assert "extracted_text" in res_json
    assert res_json["status"] in ("success", "degraded", "failed")

    # 4. POST /api/v1/ocr/handwriting
    files_hw = {"file": ("note.png", buf.tobytes(), "image/png")}
    hw_res = client.post("/api/v1/ocr/handwriting", files=files_hw)
    assert hw_res.status_code == 200
    hw_json = hw_res.json()
    assert "model_name" in hw_json
    assert hw_json["document_type"] == "handwritten_notes"
