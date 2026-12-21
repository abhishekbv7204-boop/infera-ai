import cv2
import numpy as np
import logging
import json
from typing import Union, Dict, Any, List, Optional
from pydantic import BaseModel, Field

from app.ai.provider import get_ai_provider

logger = logging.getLogger(__name__)

DOCUMENT_CATEGORIES = [
    "medical_prescription",
    "medical_report",
    "handwritten_notes",
    "printed_document",
    "invoice",
    "receipt",
    "identity_document",
    "table",
    "chart",
    "technical_diagram",
    "general_text_image"
]

CATEGORY_LABELS = {
    "medical_prescription": "Handwritten Prescription",
    "medical_report": "Medical Diagnostic Report",
    "handwritten_notes": "Handwritten Notebook / Notes",
    "printed_document": "Printed Document / Article",
    "invoice": "Invoice / Bill",
    "receipt": "Receipt / POS Slip",
    "identity_document": "Identity Document / Card",
    "table": "Structured Table / Matrix",
    "chart": "Chart / Data Visualization",
    "technical_diagram": "Technical Schematic / Diagram",
    "general_text_image": "General Text Image"
}

class ClassificationResult(BaseModel):
    category: str = Field(..., description="Detected category identifier")
    category_label: str = Field(..., description="Human-readable category label")
    confidence: float = Field(..., ge=0.0, le=1.0)
    secondary_category: Optional[str] = None
    reasoning: str
    is_handwritten: bool = False
    is_medical: bool = False
    features_detected: List[str] = []
    classification_method: str = "ai_multimodal" # 'ai_multimodal' or 'cv_heuristic'

class DocumentClassificationService:
    """
    Intelligent Document & Prescription Classifier for INFERA.
    Determines document nature without relying on filenames:
    - Multimodal AI zero-shot reasoning (Gemini / Ollama)
    - Computer Vision visual heuristic feature analysis as guaranteed offline fallback
    """

    @staticmethod
    def _extract_cv_features(img: np.ndarray) -> Dict[str, Any]:
        """
        Extracts structural, geometric, and stroke features from the image:
        - Aspect ratio (e.g. Receipt aspect ratio vs ID card standard 1.58:1)
        - Horizontal/Vertical line density (tables, forms)
        - Color distribution (monochrome receipt vs colored chart/photo ID)
        - Stroke width variance & connected component irregularity (Handwritten vs Printed)
        """
        h, w = img.shape[:2]
        aspect_ratio = round(w / max(h, 1), 2)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img

        # 1. Line detection (Horizontal & Vertical kernels)
        thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
        
        horiz_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (25, 1))
        vert_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 25))
        
        horiz_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, horiz_kernel)
        vert_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, vert_kernel)
        
        h_line_density = float(np.sum(horiz_lines > 0) / (w * h))
        v_line_density = float(np.sum(vert_lines > 0) / (w * h))

        # 2. Connected Components Analysis for text regularity
        num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(thresh)
        areas = stats[1:, cv2.CC_STAT_AREA] if num_labels > 1 else np.array([])
        
        area_variance = float(np.std(areas) / (np.mean(areas) + 1e-4)) if len(areas) > 20 else 0.0
        
        # High area/height variance usually indicates organic handwriting, low indicates mechanical typesetting
        heights = stats[1:, cv2.CC_STAT_HEIGHT] if num_labels > 1 else np.array([])
        height_variance = float(np.std(heights) / (np.mean(heights) + 1e-4)) if len(heights) > 20 else 0.0

        # 3. Color saturation check
        if len(img.shape) == 3:
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            saturation = float(np.mean(hsv[:, :, 1]))
        else:
            saturation = 0.0

        return {
            "aspect_ratio": aspect_ratio,
            "h_line_density": h_line_density,
            "v_line_density": v_line_density,
            "height_variance": height_variance,
            "area_variance": area_variance,
            "saturation": saturation,
            "num_components": num_labels
        }

    @classmethod
    def _heuristic_classify(cls, img: np.ndarray) -> ClassificationResult:
        """
        Robust rule-based computer vision classifier when offline/AI unavailable.
        """
        feats = cls._extract_cv_features(img)
        ar = feats["aspect_ratio"]
        h_lines = feats["h_line_density"]
        v_lines = feats["v_line_density"]
        h_var = feats["height_variance"]
        sat = feats["saturation"]

        features_detected = []
        is_handwritten = False
        is_medical = False

        # Receipt heuristic: very tall aspect ratio (< 0.55), narrow paper
        if ar < 0.55:
            cat = "receipt"
            conf = 0.82
            features_detected.append("narrow_vertical_aspect_ratio")
            reasoning = "Narrow aspect ratio and vertical orientation typical of thermal POS receipts."

        # Table / Matrix heuristic: high both horizontal and vertical grid line density
        elif h_lines > 0.015 and v_lines > 0.012:
            # Check if there is also significant organic handwriting variance (e.g. Rx slips with patient box)
            if h_var > 0.95 or feats["area_variance"] > 2.0:
                cat = "medical_prescription"
                is_handwritten = True
                is_medical = True
                conf = 0.85
                features_detected.append("prescription_table_with_handwritten_rx")
                reasoning = "Prescription slip with patient demographic grid and organic handwritten medication entries."
            else:
                cat = "table"
                conf = 0.86
                features_detected.append("orthogonal_grid_lines")
                reasoning = "Dense orthogonal grid lines and cell matrices detected."

        # Chart / Data Vis: high color saturation with graphic regions
        elif sat > 45.0 and (h_lines > 0.008 or v_lines > 0.008):
            cat = "chart"
            conf = 0.78
            features_detected.append("high_color_saturation_with_axes")
            reasoning = "Vibrant color saturation and structured axis patterns characteristic of charts."

        # Identity Document heuristic: standard ID card aspect ratio (1.40 to 1.75) and compact dimensions
        elif 1.40 <= ar <= 1.75 and feats["num_components"] < 400 and sat > 18.0:
            cat = "identity_document"
            conf = 0.75
            features_detected.append("id_card_aspect_ratio_and_badge_colors")
            reasoning = "Standard ID-1 card aspect ratio (1.58:1) with emblem/photo color distribution."

        # Handwriting analysis: high character height variance and non-uniform component sizes
        elif h_var > 1.25 or (h_var > 0.95 and feats["area_variance"] > 2.5):
            is_handwritten = True
            features_detected.append("irregular_organic_stroke_variance")
            # Differentiate prescription vs general notes
            if ar > 0.8 and ar < 1.4:
                cat = "medical_prescription"
                is_medical = True
                conf = 0.72
                reasoning = "Irregular handwritten stroke dynamics on standard prescription pad aspect ratio."
            else:
                cat = "handwritten_notes"
                conf = 0.74
                reasoning = "High stroke irregularity and natural handwriting variation across lines."

        # Invoice heuristic: moderate horizontal rule lines and letter-size aspect ratio
        elif h_lines > 0.008 and 0.65 <= ar <= 0.85:
            cat = "invoice"
            conf = 0.72
            features_detected.append("horizontal_rule_headers")
            reasoning = "Standard page aspect ratio with structured horizontal billing lines."

        # Default printed document
        else:
            cat = "printed_document"
            conf = 0.70
            features_detected.append("uniform_glyph_distribution")
            reasoning = "Regular geometric character alignment and mechanical glyph uniformity."

        return ClassificationResult(
            category=cat,
            category_label=CATEGORY_LABELS.get(cat, cat.replace("_", " ").title()),
            confidence=conf,
            reasoning=reasoning,
            is_handwritten=is_handwritten,
            is_medical=is_medical,
            features_detected=features_detected,
            classification_method="cv_heuristic"
        )

    @classmethod
    async def classify(cls, image_bytes: bytes, mime_type: str = "image/png") -> ClassificationResult:
        """
        Classifies an input document image using Gemini Vision / Ollama when available,
        with seamless fallback to OpenCV structural feature heuristics.
        """
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid image bytes provided for classification.")

        # Attempt Multimodal AI Classification
        try:
            ai_provider = get_ai_provider()
            categories_str = ", ".join([f"'{c}'" for c in DOCUMENT_CATEGORIES])
            prompt = f"""You are INFERA's Expert Multimodal Document & Image Classifier.
Analyze this image and classify it into exactly one of the following primary categories:
[{categories_str}]

Classification Guide:
- 'medical_prescription': Doctor handwritten prescriptions, Rx slips, drug orders.
- 'medical_report': Diagnostic lab test reports, blood tests, radiology, discharge summaries.
- 'handwritten_notes': Student notebooks, cursive notes, whiteboard photos.
- 'printed_document': Printed book pages, journal articles, typed legal contracts.
- 'invoice': Business invoices, commercial bills, statements with tax/item columns.
- 'receipt': Cash register POS slips, supermarket receipts.
- 'identity_document': Driver's licenses, passports, ID badges, citizen cards.
- 'table': Standalone spreadsheets, tabular datasets, matrix tables.
- 'chart': Line charts, bar graphs, pie charts, scatter plots.
- 'technical_diagram': Architecture diagrams, engineering schematics, flowcharts.
- 'general_text_image': Miscellaneous images with signs, street text, screenshots.

Return strictly a valid JSON object with the following schema:
{{
  "category": "<one of the exact categories above>",
  "confidence": <float between 0.0 and 1.0>,
  "secondary_category": "<optional second closest category>",
  "reasoning": "<concise 1-2 sentence evidence explanation>",
  "is_handwritten": <true/false>,
  "is_medical": <true/false>,
  "features_detected": ["<feature 1>", "<feature 2>"]
}}"""

            ai_response = await ai_provider.generate_from_image(prompt, image_bytes, mime_type)
            clean_json = ai_response.strip()
            if clean_json.startswith("```json"):
                clean_json = clean_json[7:]
            if clean_json.startswith("```"):
                clean_json = clean_json[3:]
            clean_json = clean_json.rstrip("`").strip()

            parsed = json.loads(clean_json)
            category = parsed.get("category", "").lower().strip()
            if category in DOCUMENT_CATEGORIES:
                return ClassificationResult(
                    category=category,
                    category_label=CATEGORY_LABELS.get(category, category.replace("_", " ").title()),
                    confidence=float(parsed.get("confidence", 0.92)),
                    secondary_category=parsed.get("secondary_category"),
                    reasoning=parsed.get("reasoning", "Identified via AI multimodal visual analysis."),
                    is_handwritten=bool(parsed.get("is_handwritten", False)),
                    is_medical=bool(parsed.get("is_medical", False)),
                    features_detected=parsed.get("features_detected", []),
                    classification_method="ai_multimodal"
                )
        except Exception as e:
            logger.info(f"AI classification offline or skipped: {e}. Utilizing CV heuristic classifier.")

        # Fallback to CV heuristic engine
        return cls._heuristic_classify(img)
