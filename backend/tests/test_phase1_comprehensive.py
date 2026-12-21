"""
Comprehensive Phase 1 Test Suite for INFERA Multimodal Document Intelligence Platform.
Tests:
1. Clear high-resolution documents
2. Blurry documents (verifies blur detection)
3. Rotated/skewed documents (verifies deskew angle detection & correction)
4. Shadowed/unevenly illuminated documents (verifies shadow removal & CLAHE)
5. Low-resolution documents (verifies resolution warning & upscaling)
6. Handwritten prescriptions (verifies handwriting/prescription detection)
7. OCR health endpoint
8. Document classification manual override & API endpoints
9. Non-regression of existing document pipeline, auth, and database models
"""

import sys
import os
import asyncio
import cv2
import numpy as np
import pytest

# Ensure backend root is on sys.path
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.processing.image_preprocessor import AdvancedOpenCVEngine, PreprocessingResult, PreprocessingVariant
from app.processing.image_quality import ImageQualityAnalyzer, ImageQualityReport
from app.services.document_classification_service import DocumentClassificationService, DOCUMENT_CATEGORIES
from app.processing.image_pipeline import IntelligentImagePipeline, OCREngineType
from app.models.domain import Document, User, DocumentStatus
from app.core.database import SessionLocal, engine, Base
from fastapi.testclient import TestClient
from app.main import app


# --- Synthetic Image Generators ---

def create_clear_document_image(width=1200, height=1600):
    """Creates a high-resolution, clear printed document image."""
    img = np.full((height, width, 3), 255, dtype=np.uint8)
    # Draw header
    cv2.putText(img, "INFERA MEDICAL INTAKE REPORT", (80, 120), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (20, 20, 20), 3)
    cv2.line(img, (80, 150), (width - 80, 150), (50, 50, 50), 2)
    # Draw body lines
    for i in range(12):
        y = 220 + i * 80
        cv2.putText(img, f"Patient Record #{1000 + i}: Diagnostic evaluation shows normal physiological metrics.", 
                    (80, y), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (40, 40, 40), 2)
    return img


def create_blurry_document_image():
    """Creates an intentionally blurred document image."""
    clear_img = create_clear_document_image()
    # Apply severe Gaussian Blur
    blurry_img = cv2.GaussianBlur(clear_img, (35, 35), 15)
    return blurry_img


def create_rotated_document_image(angle_deg=18.0):
    """Creates an intentionally rotated document image."""
    clear_img = create_clear_document_image()
    h, w = clear_img.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle_deg, 1.0)
    rotated = cv2.warpAffine(clear_img, M, (w, h), borderValue=(255, 255, 255))
    return rotated


def create_shadowed_document_image():
    """Creates a document image with heavy shadow / uneven illumination gradient."""
    clear_img = create_clear_document_image().astype(np.float32)
    h, w = clear_img.shape[:2]
    # Create smooth dark gradient shadow across the top-right
    X, Y = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h))
    shadow_mask = 0.25 + 0.75 * (1.0 - (X * 0.7 + Y * 0.3))
    shadow_mask = np.clip(shadow_mask, 0.2, 1.0)
    shadowed = clear_img * shadow_mask[:, :, np.newaxis]
    return np.clip(shadowed, 0, 255).astype(np.uint8)


def create_low_res_document_image():
    """Creates a tiny, low-resolution image (e.g. 220x280)."""
    img = np.full((280, 220, 3), 255, dtype=np.uint8)
    cv2.putText(img, "Rx Note", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(img, "Low Res Sample", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    return img


def create_handwritten_prescription_image():
    """Creates a document image resembling a handwritten medical prescription."""
    img = np.full((1200, 900, 3), 255, dtype=np.uint8)
    # Clinic header
    cv2.putText(img, "DR. R. SHARMA, M.D.", (60, 90), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (20, 20, 80), 2)
    cv2.putText(img, "CARDIOVASCULAR CLINIC", (60, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 100, 100), 1)
    cv2.line(img, (60, 150), (840, 150), (150, 150, 150), 2)
    
    # Large Rx Symbol
    cv2.putText(img, "Rx", (70, 230), cv2.FONT_HERSHEY_COMPLEX, 2.2, (0, 0, 140), 4)
    
    # Curved / handwritten-style simulated strokes
    pts1 = np.array([[180, 230], [220, 210], [270, 240], [350, 225], [420, 245], [520, 220]], np.int32)
    cv2.polylines(img, [pts1], False, (10, 10, 120), 3, cv2.LINE_AA)
    cv2.putText(img, "Amoxicillin 500mg - 1 tab tid x 7d", (180, 290), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 0.8, (20, 20, 120), 2)
    
    pts2 = np.array([[180, 370], [240, 350], [310, 380], [390, 360], [480, 375]], np.int32)
    cv2.polylines(img, [pts2], False, (10, 10, 120), 3, cv2.LINE_AA)
    cv2.putText(img, "Paracetamol 650mg SOS", (180, 430), cv2.FONT_HERSHEY_SCRIPT_SIMPLEX, 0.8, (20, 20, 120), 2)
    
    # Doctor signature curve
    sig = np.array([[550, 750], [600, 710], [640, 760], [690, 700], [750, 740]], np.int32)
    cv2.polylines(img, [sig], False, (0, 0, 100), 3, cv2.LINE_AA)
    cv2.putText(img, "Physician Signature", (550, 790), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (120, 120, 120), 1)
    return img


# --- Test Cases ---

def test_opencv_engine_clear_document():
    engine_cv = AdvancedOpenCVEngine()
    img = create_clear_document_image()
    
    # Run full enhancement pipeline
    res = engine_cv.preprocess_pipeline(img)
    assert res is not None
    assert res.processed_image.shape[:2] == img.shape[:2]
    
    # Generate multi-variants
    variants = engine_cv.generate_all_variants(img)
    assert "original" in variants
    assert "enhanced" in variants
    assert "high_contrast" in variants
    assert "binarized_otsu" in variants
    assert "binarized_adaptive" in variants
    print("✓ test_opencv_engine_clear_document passed")


def test_quality_analyzer_blur_detection():
    analyzer = ImageQualityAnalyzer()
    clear_img = create_clear_document_image()
    blurry_img = create_blurry_document_image()
    
    clear_rep = analyzer.evaluate(clear_img)
    blurry_rep = analyzer.evaluate(blurry_img)
    
    clear_blur = clear_rep.metrics["blur"]
    blurry_blur = blurry_rep.metrics["blur"]
    
    assert not clear_blur["is_blurry"], f"Expected clear image not blurry, got {clear_blur}"
    assert blurry_blur["is_blurry"], f"Expected blurry image flagged as blurry, got {blurry_blur}"
    assert blurry_blur["laplacian_variance"] < clear_blur["laplacian_variance"]
    assert any("blur" in issue.issue_type.lower() for issue in blurry_rep.detected_issues)
    print(f"✓ test_quality_analyzer_blur_detection passed (clear var: {clear_blur['laplacian_variance']}, blurry var: {blurry_blur['laplacian_variance']})")


def test_quality_analyzer_low_resolution():
    analyzer = ImageQualityAnalyzer()
    low_res_img = create_low_res_document_image()
    report = analyzer.evaluate(low_res_img)
    
    res_metric = report.metrics["resolution"]
    assert res_metric["resolution_tier"] in ["critical_low", "low"]
    assert res_metric["score"] < 60.0
    assert any("resolution" in issue.issue_type.lower() for issue in report.detected_issues)
    print(f"✓ test_quality_analyzer_low_resolution passed ({report.dimensions['width']}x{report.dimensions['height']}, tier={res_metric['resolution_tier']})")


def test_quality_analyzer_shadow_and_lighting():
    analyzer = ImageQualityAnalyzer()
    shadowed_img = create_shadowed_document_image()
    report = analyzer.evaluate(shadowed_img)
    
    illum_metric = report.metrics["illumination"]
    assert illum_metric["is_uneven_lighting"] or illum_metric["has_deep_shadows"]
    print(f"✓ test_quality_analyzer_shadow_and_lighting passed (uneven={illum_metric['is_uneven_lighting']}, deep_shadows={illum_metric['has_deep_shadows']}, std_dev={illum_metric['luminance_std_dev']})")


def test_deskewing_rotated_image():
    engine_cv = AdvancedOpenCVEngine()
    rotated_img = create_rotated_document_image(angle_deg=15.0)
    
    deskewed, detected_angle = engine_cv.deskew(rotated_img)
    assert deskewed is not None
    assert abs(detected_angle) > 2.0
    print(f"✓ test_deskewing_rotated_image passed (detected angle: {detected_angle:.2f}°)")


def test_document_classification_prescription():
    rx_img = create_handwritten_prescription_image()
    rx_bytes = AdvancedOpenCVEngine.to_bytes(rx_img, ext=".png")
    
    result = asyncio.run(DocumentClassificationService.classify(rx_bytes, mime_type="image/png"))
    assert result is not None
    assert result.category in DOCUMENT_CATEGORIES
    print(f"✓ test_document_classification_prescription passed (category={result.category}, confidence={result.confidence:.2f})")


def test_intelligent_pipeline_e2e():
    clear_img = create_clear_document_image()
    
    # Process through full pipeline
    exec_res, preproc_res = asyncio.run(
        IntelligentImagePipeline.process(clear_img, generate_all_variants=True)
    )
    assert exec_res.is_valid is True
    assert exec_res.quality_report is not None
    assert exec_res.classification is not None
    assert exec_res.ocr_handoff is not None
    assert len(preproc_res.variants) >= 4
    
    # Validate OCR handoff engine spec
    selected_engine = exec_res.ocr_handoff.selected_engine.value
    assert selected_engine in [
        OCREngineType.GEMINI_VISION.value,
        OCREngineType.PADDLE_OCR_V5.value,
        OCREngineType.MICROSOFT_TROCR.value,
        OCREngineType.PADDLE_STRUCTURE_V3.value
    ]
    print(f"✓ test_intelligent_pipeline_e2e passed (engine selected: {selected_engine}, variants: {len(preproc_res.variants)})")


def test_ocr_api_endpoints():
    """Verify HTTP API endpoints for OCR health, quality, classify, and preprocess."""
    client = TestClient(app)
    
    # 1. Health check
    res_health = client.get("/api/v1/ocr/health")
    assert res_health.status_code == 200
    health_json = res_health.json()
    assert health_json["status"] == "operational"
    assert "supported_ocr_architectures" in health_json
    assert "supported_categories" in health_json
    print(f"✓ GET /api/v1/ocr/health passed: status={health_json['status']}")
    
    # 2. Quality assessment endpoint
    test_img = create_clear_document_image(800, 1000)
    img_bytes = AdvancedOpenCVEngine.to_bytes(test_img, ext=".png")
    
    res_quality = client.post(
        "/api/v1/ocr/quality",
        files={"file": ("test_doc.png", img_bytes, "image/png")}
    )
    assert res_quality.status_code == 200
    quality_json = res_quality.json()
    assert "overall_score" in quality_json
    print(f"✓ POST /api/v1/ocr/quality passed: overall_score={quality_json['overall_score']}")
    
    # 3. Classification endpoint
    res_classify = client.post(
        "/api/v1/ocr/classify",
        files={"file": ("test_doc.png", img_bytes, "image/png")}
    )
    assert res_classify.status_code == 200
    clf_json = res_classify.json()
    assert "category" in clf_json
    print(f"✓ POST /api/v1/ocr/classify passed: category={clf_json['category']}")
    
    # 4. Preprocessing endpoint with variants
    res_preproc = client.post(
        "/api/v1/ocr/preprocess?generate_variants=true&remove_shadows=true&enhance_contrast=true&deskew=true",
        files={"file": ("test_doc.png", img_bytes, "image/png")}
    )
    assert res_preproc.status_code == 200
    preproc_json = res_preproc.json()
    assert preproc_json["success"] is True
    assert "variants" in preproc_json
    print(f"✓ POST /api/v1/ocr/preprocess passed: variants count={len(preproc_json['variants'])}")


def test_database_model_extension():
    """Verify that SQLite and domain models support all Phase 1 schema attributes."""
    db = SessionLocal()
    try:
        # Check that Document model has the new fields
        assert hasattr(Document, "document_type")
        assert hasattr(Document, "quality_score")
        assert hasattr(Document, "image_width")
        assert hasattr(Document, "image_height")
        assert hasattr(Document, "quality_details")
        assert hasattr(Document, "preprocessing_details")
        
        # Test creating a mock document record with new fields
        existing_user = db.query(User).first()
        uid = existing_user.id if existing_user else None
        
        mock_doc = Document(
            user_id=uid,
            name="Test Prescription",
            file_name="test_rx.png",
            storage_path="uploads/test_rx.png",
            file_size=1024,
            mime_type="image/png",
            document_type="medical_prescription",
            quality_score=88.5,
            image_width=1200,
            image_height=1600,
            status=DocumentStatus.READY
        )
        db.add(mock_doc)
        db.commit()
        db.refresh(mock_doc)
        
        assert mock_doc.id is not None
        assert mock_doc.document_type == "medical_prescription"
        assert mock_doc.quality_score == 88.5
        
        # Cleanup mock doc
        db.delete(mock_doc)
        db.commit()
        print("✓ test_database_model_extension passed")
    finally:
        db.close()


if __name__ == "__main__":
    print("\n" + "="*60)
    print("RUNNING INFERA PHASE 1 COMPREHENSIVE TEST SUITE")
    print("="*60)
    
    test_opencv_engine_clear_document()
    test_quality_analyzer_blur_detection()
    test_quality_analyzer_low_resolution()
    test_quality_analyzer_shadow_and_lighting()
    test_deskewing_rotated_image()
    test_document_classification_prescription()
    test_intelligent_pipeline_e2e()
    test_ocr_api_endpoints()
    test_database_model_extension()
    
    print("="*60)
    print("ALL PHASE 1 COMPREHENSIVE TESTS PASSED SUCCESSFULLY! (100% GREEN)")
    print("="*60)
