import cv2
import numpy as np
import logging
from typing import Union, Dict, Any, List, Optional, Tuple
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class QualityIssue(BaseModel):
    issue_type: str
    severity: str # 'low' | 'medium' | 'high' | 'critical'
    message: str
    recommendation: str

class ImageQualityReport(BaseModel):
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Overall quality score from 0 to 100")
    quality_rating: str = Field(..., description="Rating: excellent, good, fair, poor, unusable")
    is_acceptable_for_ocr: bool
    dimensions: Dict[str, int]
    metrics: Dict[str, Any]
    detected_issues: List[QualityIssue] = []
    recommended_preset: str

class ImageQualityAnalyzer:
    """
    Comprehensive Image Quality Assessment Engine for INFERA.
    Detects physical image flaws before document recognition:
    - Blur & optical defocus
    - Low resolution
    - Uneven illumination & harsh shadows
    - Overexposure & Underexposure
    - Skew & rotation
    - Incomplete/cropped document margins
    - High-frequency sensor or compression noise
    """

    @staticmethod
    def _to_gray(image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 2:
            return image
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    @classmethod
    def analyze_blur(cls, gray: np.ndarray) -> Dict[str, Any]:
        """Calculates blur via modified Laplacian variance and gradient energy."""
        lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        edge_energy = float(np.mean(sobelx**2 + sobely**2))

        # Scoring curve
        if lap_var < 50:
            status = "severe_blur"
            score = max(5.0, (lap_var / 50.0) * 35.0)
        elif lap_var < 130:
            status = "moderate_blur"
            score = 35.0 + ((lap_var - 50.0) / 80.0) * 35.0
        else:
            status = "sharp"
            score = min(100.0, 70.0 + ((lap_var - 130.0) / 300.0) * 30.0)

        return {
            "laplacian_variance": round(lap_var, 2),
            "edge_energy": round(edge_energy, 2),
            "status": status,
            "score": round(score, 1),
            "is_blurry": lap_var < 100.0
        }

    @classmethod
    def analyze_resolution(cls, shape: Tuple[int, int]) -> Dict[str, Any]:
        """Evaluates image dimensions and pixel count."""
        h, w = shape[:2]
        total_pixels = w * h
        megapixels = round(total_pixels / 1_000_000.0, 2)
        min_dim = min(w, h)

        if min_dim < 500 or megapixels < 0.4:
            score = 25.0
            tier = "critical_low"
        elif min_dim < 900 or megapixels < 1.0:
            score = 55.0
            tier = "low"
        elif min_dim < 1600 or megapixels < 3.0:
            score = 80.0
            tier = "standard"
        else:
            score = 98.0
            tier = "high"

        return {
            "width": w,
            "height": h,
            "megapixels": megapixels,
            "min_dimension": min_dim,
            "resolution_tier": tier,
            "score": score
        }

    @classmethod
    def analyze_illumination_and_shadows(cls, gray: np.ndarray) -> Dict[str, Any]:
        """
        Detects uneven lighting and harsh cast shadows by dividing the image
        into a 4x4 spatial grid and computing mean luminance variance.
        """
        h, w = gray.shape[:2]
        grid_rows, grid_cols = 4, 4
        sub_h, sub_w = h // grid_rows, w // grid_cols
        
        means = []
        for r in range(grid_rows):
            for c in range(grid_cols):
                cell = gray[r*sub_h : (r+1)*sub_h, c*sub_w : (c+1)*sub_w]
                means.append(float(np.mean(cell)))

        means = np.array(means)
        mean_lum = float(np.mean(means))
        std_lum = float(np.std(means))
        ratio_max_min = float(np.max(means) / (np.min(means) + 1e-4))

        # Uniformity: lower std dev means more uniform lighting
        # Standard deviation > 35 indicates noticeable shadow gradient
        is_uneven = std_lum > 32.0 or ratio_max_min > 2.2
        has_deep_shadows = float(np.min(means)) < 55.0 and mean_lum > 130.0

        score = max(20.0, min(100.0, 100.0 - (std_lum * 1.5)))

        return {
            "mean_luminance": round(mean_lum, 1),
            "luminance_std_dev": round(std_lum, 2),
            "max_to_min_ratio": round(ratio_max_min, 2),
            "is_uneven_lighting": is_uneven,
            "has_deep_shadows": has_deep_shadows,
            "score": round(score, 1)
        }

    @classmethod
    def analyze_exposure(cls, gray: np.ndarray) -> Dict[str, Any]:
        """Measures highlight overexposure and shadow underexposure clipping."""
        total = gray.size
        # Pure/near-white clipping (> 250)
        over_clipped = float(np.sum(gray >= 252) / total * 100.0)
        # Near-black clipping (< 12)
        under_clipped = float(np.sum(gray <= 10) / total * 100.0)

        is_overexposed = over_clipped > 18.0
        is_underexposed = under_clipped > 25.0

        penalty = (over_clipped * 1.5) + (under_clipped * 1.5)
        score = max(15.0, min(100.0, 100.0 - penalty))

        return {
            "overexposed_percent": round(over_clipped, 2),
            "underexposed_percent": round(under_clipped, 2),
            "is_overexposed": is_overexposed,
            "is_underexposed": is_underexposed,
            "score": round(score, 1)
        }

    @classmethod
    def analyze_skew_and_rotation(cls, gray: np.ndarray) -> Dict[str, Any]:
        """Measures orientation tilt in the document."""
        try:
            thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            pts = np.column_stack(np.where(thresh > 0))
            if len(pts) < 100:
                return {"skew_angle": 0.0, "is_rotated": False, "score": 100.0}

            min_rect = cv2.minAreaRect(pts)
            angle = min_rect[-1]
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle

            skew = round(float(angle), 2)
            is_skewed = abs(skew) >= 1.5

            penalty = min(50.0, abs(skew) * 3.0)
            score = max(40.0, 100.0 - penalty)

            return {
                "skew_angle": skew,
                "is_rotated": is_skewed,
                "score": round(score, 1)
            }
        except Exception:
            return {"skew_angle": 0.0, "is_rotated": False, "score": 90.0}

    @classmethod
    def analyze_noise(cls, gray: np.ndarray) -> Dict[str, Any]:
        """Estimates high-frequency noise using median difference standard deviation."""
        blurred = cv2.medianBlur(gray, 3)
        noise = cv2.absdiff(gray, blurred)
        noise_sigma = float(np.std(noise))

        # Higher sigma = more noise grain
        is_noisy = noise_sigma > 12.0
        score = max(20.0, min(100.0, 100.0 - (noise_sigma * 3.5)))

        return {
            "noise_sigma": round(noise_sigma, 2),
            "is_excessively_noisy": is_noisy,
            "score": round(score, 1)
        }

    @classmethod
    def analyze_border_truncation(cls, gray: np.ndarray) -> Dict[str, Any]:
        """
        Checks whether text or key document content crosses the outer 1.5% margin,
        indicating a cut-off or incomplete document photograph.
        """
        h, w = gray.shape[:2]
        margin_y = max(3, int(h * 0.015))
        margin_x = max(3, int(w * 0.015))

        # Invert Otsu to find text
        thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
        
        top_cut = bool(np.sum(thresh[:margin_y, :]) > 0)
        bottom_cut = bool(np.sum(thresh[h - margin_y:, :]) > 0)
        left_cut = bool(np.sum(thresh[:, :margin_x]) > 0)
        right_cut = bool(np.sum(thresh[:, w - margin_x:]) > 0)

        cut_edges = sum([top_cut, bottom_cut, left_cut, right_cut])
        is_truncated = cut_edges >= 2

        score = 100.0 - (cut_edges * 12.0)

        return {
            "truncated_edges": {
                "top": top_cut,
                "bottom": bottom_cut,
                "left": left_cut,
                "right": right_cut
            },
            "cut_edge_count": cut_edges,
            "is_likely_cut_off": is_truncated,
            "score": max(40.0, score)
        }

    # -------------------------------------------------------------
    # Full Image Quality Evaluation
    # -------------------------------------------------------------
    @classmethod
    def evaluate(cls, input_data: Union[bytes, str, np.ndarray]) -> ImageQualityReport:
        """
        Generates a comprehensive ImageQualityReport for any document image.
        """
        # Load image
        if isinstance(input_data, np.ndarray):
            img = input_data
        elif isinstance(input_data, bytes):
            nparr = np.frombuffer(input_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        elif isinstance(input_data, str):
            img = cv2.imread(input_data, cv2.IMREAD_COLOR)
        else:
            raise TypeError("Unsupported image format")

        if img is None:
            raise ValueError("Could not decode image for quality evaluation.")

        gray = cls._to_gray(img)
        h, w = img.shape[:2]

        # Component Analyses
        blur_res = cls.analyze_blur(gray)
        res_res = cls.analyze_resolution((h, w))
        illum_res = cls.analyze_illumination_and_shadows(gray)
        exp_res = cls.analyze_exposure(gray)
        skew_res = cls.analyze_skew_and_rotation(gray)
        noise_res = cls.analyze_noise(gray)
        trunc_res = cls.analyze_border_truncation(gray)

        # Weighted Composite Quality Score (0 - 100)
        weights = {
            "blur": 0.28,
            "resolution": 0.24,
            "illumination": 0.16,
            "exposure": 0.12,
            "skew": 0.10,
            "noise": 0.06,
            "truncation": 0.04
        }
        
        composite_score = (
            blur_res["score"] * weights["blur"] +
            res_res["score"] * weights["resolution"] +
            illum_res["score"] * weights["illumination"] +
            exp_res["score"] * weights["exposure"] +
            skew_res["score"] * weights["skew"] +
            noise_res["score"] * weights["noise"] +
            trunc_res["score"] * weights["truncation"]
        )
        composite_score = round(max(0.0, min(100.0, composite_score)), 1)

        # Rating categorization
        if composite_score >= 85.0:
            rating = "excellent"
        elif composite_score >= 70.0:
            rating = "good"
        elif composite_score >= 50.0:
            rating = "fair"
        elif composite_score >= 30.0:
            rating = "poor"
        else:
            rating = "unusable"

        is_acceptable = composite_score >= 45.0 and not (blur_res["status"] == "severe_blur" and res_res["score"] < 40.0)

        # Collect actionable issues
        issues: List[QualityIssue] = []

        if blur_res["is_blurry"]:
            issues.append(QualityIssue(
                issue_type="blur",
                severity="high" if blur_res["status"] == "severe_blur" else "medium",
                message=f"Defocus or motion blur detected (Variance: {blur_res['laplacian_variance']}).",
                recommendation="Retake photograph with steady hands or tap to focus directly on handwriting."
            ))

        if res_res["score"] < 60.0:
            issues.append(QualityIssue(
                issue_type="low_resolution",
                severity="high" if res_res["score"] < 40.0 else "medium",
                message=f"Image resolution ({w}x{h}, {res_res['megapixels']} MP) is below standard OCR threshold.",
                recommendation="Upload a higher resolution scan or 1080p+ photograph for accurate recognition."
            ))

        if illum_res["is_uneven_lighting"] or illum_res["has_deep_shadows"]:
            issues.append(QualityIssue(
                issue_type="uneven_illumination",
                severity="high" if illum_res["has_deep_shadows"] else "medium",
                message="Harsh lighting gradient or mobile camera shadow detected across document.",
                recommendation="Position camera perpendicular to document without casting direct hand/phone shadows."
            ))

        if exp_res["is_overexposed"]:
            issues.append(QualityIssue(
                issue_type="overexposure",
                severity="medium",
                message=f"Severe flash glare or overexposure detected ({exp_res['overexposed_percent']}% clipped).",
                recommendation="Turn off direct camera flash and use ambient diffuse room lighting."
            ))

        if exp_res["is_underexposed"]:
            issues.append(QualityIssue(
                issue_type="underexposure",
                severity="medium",
                message="Document appears very dark with shadow clipping.",
                recommendation="Increase lighting or use document scanner app."
            ))

        if skew_res["is_rotated"]:
            issues.append(QualityIssue(
                issue_type="skewed_rotation",
                severity="low",
                message=f"Document tilted by {skew_res['skew_angle']} degrees.",
                recommendation="Automatic deskewing will realign text horizontally."
            ))

        if trunc_res["is_likely_cut_off"]:
            issues.append(QualityIssue(
                issue_type="truncated_margins",
                severity="medium",
                message="Text appears cut off at image boundaries.",
                recommendation="Frame document completely within the camera viewfinder."
            ))

        # Select recommended preprocessing preset
        if illum_res["has_deep_shadows"] or illum_res["is_uneven_lighting"]:
            preset = "shadow_removal_clahe"
        elif blur_res["is_blurry"]:
            preset = "unsharp_contrast_boost"
        elif skew_res["is_rotated"] and not illum_res["is_uneven_lighting"]:
            preset = "deskew_only"
        elif noise_res["is_excessively_noisy"]:
            preset = "bilateral_denoise_heavy"
        else:
            preset = "standard_enhanced"

        return ImageQualityReport(
            overall_score=composite_score,
            quality_rating=rating,
            is_acceptable_for_ocr=is_acceptable,
            dimensions={"width": w, "height": h},
            metrics={
                "blur": blur_res,
                "resolution": res_res,
                "illumination": illum_res,
                "exposure": exp_res,
                "skew": skew_res,
                "noise": noise_res,
                "truncation": trunc_res
            },
            detected_issues=issues,
            recommended_preset=preset
        )
