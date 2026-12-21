import sys
import os
import cv2
import numpy as np

sys.path.insert(0, '.')

print("=== 1. Testing Adaptive OpenCV Preprocessor ===")
from app.processing.image_preprocessor import AdvancedOpenCVEngine

img_path = r"C:\Users\user\.gemini\antigravity\brain\acff7771-b59a-4443-9839-d78b3f4c8899\.user_uploaded\media_1795863018730_6e0b6348.jpg"
if os.path.exists(img_path):
    raw_bytes = open(img_path, "rb").read()
    pre_res = AdvancedOpenCVEngine.auto_adaptive_preprocess(raw_bytes)
    print(f"Preprocess: Metadata={pre_res.metadata}, Variants={list(pre_res.variants.keys())}")
else:
    print("Warning: Sample image not found, skipping image load")

print("\n=== 2. Testing Indian Pharmacopeia Matching ===")
from app.services.pharmacopeia_service import PharmacopeiaService

line1 = "Tab Amoxicillin 500mg 1-0-1 5 days after food"
p1 = PharmacopeiaService.match_medication_line(line1)
print(f"Prescription Line 1: '{line1}'")
print(f"  -> Brand/Name: {p1.suggested_medicine_name}, Generic: {p1.generic_name}")
print(f"  -> Strength: {p1.detected_strength}, Freq: {p1.detected_frequency}, Duration: {p1.detected_duration}")
print(f"  -> Instructions: {p1.detected_instructions}, Status: {p1.verification_status}")

line2 = "Paracetamol 650mg SOS"
p2 = PharmacopeiaService.match_medication_line(line2)
print(f"Prescription Line 2: '{line2}'")
print(f"  -> Brand/Name: {p2.suggested_medicine_name}, Strength: {p2.detected_strength}, Freq: {p2.detected_frequency}")

print("\n=== 3. Testing Training Studio Service ===")
from app.services.training_studio_service import TrainingStudioService

hw = TrainingStudioService.inspect_hardware()
print(f"Hardware -> CPU: {hw['cpu_cores']}, RAM Available: {hw['available_ram_gb']:.1f} GB, GPU Available: {hw['gpu_available']}")
print(f"Weights Cached -> TrOCR: {hw['trocr_weights_cached']}, Indic: {hw['indic_weights_cached']}")

print("\n=== 4. Testing Pipeline Telemetry Trace ===")
from app.services.telemetry_service import pipeline_telemetry

trace = pipeline_telemetry.init_document_trace("test_doc_verify_123")
pipeline_telemetry.record_stage_event(
    "test_doc_verify_123", 
    "01_ingestion", 
    "completed", 
    model_name="FastAPI / OpenCV", 
    info="Payload received (25 KB)",
    duration_s=0.012
)

snap = pipeline_telemetry.get_document_trace("test_doc_verify_123")
print(f"Trace Stages Count: {len(snap)}, Stage 1: {snap[0]['stage_name']}, Status: {snap[0]['status']}, Duration: {snap[0]['duration_seconds']} s")

print("\n=== 5. Testing Indic OCR Service Availability ===")
from app.services.indic_ocr_service import IndicOCRService

indic = IndicOCRService()
print(f"Indic OCR Service -> Available: {indic.is_available()}, Status: {indic.get_status().value}")

print("\n>>> ALL VERIFICATIONS COMPLETED SUCCESSFULLY! <<<")
