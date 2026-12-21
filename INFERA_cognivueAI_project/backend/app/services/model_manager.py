import os
import time
import logging
import gc
from typing import Dict, Any, List, Optional

from app.schemas.ocr_schemas import (
    ModelInitializationStatus,
    OCRModelInfo,
    OCRModelsStatusResponse
)
from app.services.gemini_vision_service import GeminiVisionService
from app.services.paddleocr_service import PaddleOCRService
from app.services.trocr_service import TrOCRService
from app.services.pp_structure_service import PPStructureService
from app.services.indic_ocr_service import IndicOCRService
from app.services.ollama_vision_service import OllamaVisionService

logger = logging.getLogger(__name__)

class OCRModelManager:
    """
    Centralized Model Lifecycle & Memory Manager for INFERA Multi-Engine OCR.
    
    Principles:
    1. Lazy loading: Zero memory allocation on server startup.
    2. CPU inference prioritization with RAM safeguards.
    3. Isolated error boundaries.
    4. Runtime enable/disable controls.
    """

    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(OCRModelManager, cls).__new__(cls)
            cls._instance._init_manager()
        return cls._instance

    def _init_manager(self):
        # Service instances (not loaded yet)
        self.gemini_service = GeminiVisionService()
        self.paddle_service = PaddleOCRService()
        self.trocr_service = TrOCRService()
        self.pp_structure_service = PPStructureService()
        self.indic_service = IndicOCRService()
        self.ollama_service = OllamaVisionService()

        # Model configs and enabled toggles
        self.model_configs: Dict[str, Dict[str, Any]] = {
            "gemini_vision": {
                "display_name": "Google Gemini Vision",
                "engine_type": "multimodal_foundation_model",
                "service": self.gemini_service,
                "is_enabled": os.environ.get("ENABLE_GEMINI_VISION", "true").lower() in ("true", "1", "yes"),
                "device": "cloud_api",
                "description": "High-accuracy multimodal AI for complex document understanding, handwritten prescriptions, and clinical JSON extraction."
            },
            "paddleocr_pp_ocr_v5": {
                "display_name": "PaddleOCR PP-OCRv5",
                "engine_type": "deep_learning_ocr",
                "service": self.paddle_service,
                "is_enabled": os.environ.get("ENABLE_PADDLEOCR", "true").lower() in ("true", "1", "yes"),
                "device": "cpu",
                "description": "Lightweight ultra-fast text detection (DBNet) and recognition (SVTR) for dense printed documents and receipts."
            },
            "indic_ocr_devanagari_v5": {
                "display_name": "Indic OCR (Devanagari / Hindi)",
                "engine_type": "deep_learning_indic_ocr",
                "service": self.indic_service,
                "is_enabled": os.environ.get("ENABLE_INDIC_OCR", "true").lower() in ("true", "1", "yes"),
                "device": "cpu",
                "description": "Specialized OCR engine for Hindi, Sanskrit, Marathi, Devanagari numerals and Indian hospital prescriptions."
            },
            "microsoft_trocr": {
                "display_name": "Microsoft TrOCR (Handwritten)",
                "engine_type": "vision_encoder_decoder_transformer",
                "service": self.trocr_service,
                "is_enabled": os.environ.get("ENABLE_TROCR", "true").lower() in ("true", "1", "yes"),
                "device": "cpu",
                "description": "Transformer-based handwriting line recognition model for organic cursive writing and handwritten notebooks."
            },
            "paddleocr_pp_structure_v3": {
                "display_name": "PaddleOCR PP-StructureV3",
                "engine_type": "layout_and_table_parser",
                "service": self.pp_structure_service,
                "is_enabled": os.environ.get("ENABLE_PP_STRUCTURE", "true").lower() in ("true", "1", "yes"),
                "device": "cpu",
                "description": "Intelligent layout analysis, structured HTML table extraction, and reading order preservation."
            },
            "ollama_vision": {
                "display_name": "Ollama Local Vision (Llama 3.2 / LLaVA)",
                "engine_type": "local_multimodal_vision",
                "service": self.ollama_service,
                "is_enabled": os.environ.get("ENABLE_OLLAMA_VISION", "true").lower() in ("true", "1", "yes"),
                "device": "local_gpu_cpu",
                "description": "Local zero-cloud multimodal vision model for private on-premise clinical and document analysis."
            }
        }

    def get_service(self, model_key: str):
        """Retrieves the service instance for a given model key."""
        config = self.model_configs.get(model_key)
        if not config:
            raise ValueError(f"Unknown OCR model key: '{model_key}'. Supported keys: {list(self.model_configs.keys())}")
        return config["service"]

    def is_model_enabled(self, model_key: str) -> bool:
        config = self.model_configs.get(model_key)
        return config["is_enabled"] if config else False

    def enable_model(self, model_key: str):
        if model_key in self.model_configs:
            self.model_configs[model_key]["is_enabled"] = True
            logger.info(f"Model '{model_key}' enabled.")

    def disable_model(self, model_key: str):
        if model_key in self.model_configs:
            self.model_configs[model_key]["is_enabled"] = False
            self.unload_model(model_key)
            logger.info(f"Model '{model_key}' disabled and unloaded.")

    def load_model(self, model_key: str) -> bool:
        """Explicitly loads a model into memory."""
        config = self.model_configs.get(model_key)
        if not config:
            return False
        if not config["is_enabled"]:
            return False
        service = config["service"]
        if hasattr(service, "load_model"):
            return service.load_model()
        return service.is_available()

    def unload_model(self, model_key: str):
        """Unloads a model from memory to free RAM."""
        config = self.model_configs.get(model_key)
        if config and hasattr(config["service"], "unload_model"):
            config["service"].unload_model()
        gc.collect()

    def unload_all_models(self):
        """Unloads all models from memory."""
        for key in self.model_configs:
            self.unload_model(key)
        gc.collect()

    def get_model_status_report(self) -> OCRModelsStatusResponse:
        """Returns structured diagnostic status and memory telemetry for all 4 models."""
        active_models: List[OCRModelInfo] = []
        loaded_count = 0

        for key, conf in self.model_configs.items():
            service = conf["service"]
            status = service.get_status() if hasattr(service, "get_status") else ModelInitializationStatus.UNLOADED
            is_avail = service.is_available() if hasattr(service, "is_available") else False

            if status == ModelInitializationStatus.READY:
                loaded_count += 1

            # Estimate memory footprint
            mem_mb = 0.0
            if key == "microsoft_trocr" and status == ModelInitializationStatus.READY:
                mem_mb = 650.0 # ~650MB RAM for TrOCR Base
            elif key.startswith("paddleocr") and status == ModelInitializationStatus.READY:
                mem_mb = 180.0 # ~180MB RAM for PaddleOCR

            init_time = getattr(service, "_initialization_time", None)

            active_models.append(OCRModelInfo(
                model_id=key,
                display_name=conf["display_name"],
                engine_type=conf["engine_type"],
                status=status,
                is_available=is_avail,
                is_enabled=conf["is_enabled"],
                device=conf["device"],
                memory_footprint_mb=mem_mb,
                initialization_time_s=init_time,
                description=conf["description"]
            ))

        routing_matrix = {
            "medical_prescription": ["gemini_vision", "microsoft_trocr"],
            "handwritten_notes": ["microsoft_trocr", "gemini_vision"],
            "printed_document": ["paddleocr_pp_ocr_v5", "gemini_vision"],
            "table_document": ["paddleocr_pp_structure_v3", "paddleocr_pp_ocr_v5"],
            "medical_report": ["paddleocr_pp_ocr_v5", "gemini_vision"],
            "complex_document": ["paddleocr_pp_structure_v3", "gemini_vision"],
            "invoice": ["paddleocr_pp_ocr_v5", "gemini_vision"],
            "receipt": ["paddleocr_pp_ocr_v5", "gemini_vision"]
        }

        return OCRModelsStatusResponse(
            active_models=active_models,
            default_routing_matrix=routing_matrix,
            total_loaded_models=loaded_count
        )

# Global singleton
ocr_model_manager = OCRModelManager()
