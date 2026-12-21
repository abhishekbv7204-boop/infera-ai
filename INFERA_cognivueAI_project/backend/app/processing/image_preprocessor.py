import cv2
import numpy as np
import logging
from typing import Union, Tuple, Dict, Any, List, Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

@dataclass
class PreprocessingVariant:
    variant_name: str
    description: str
    processed_bytes: bytes
    dimensions: Dict[str, int]
    channels: int
    format: str

@dataclass
class PreprocessingResult:
    processed_bytes: bytes
    processed_image: np.ndarray
    metadata: Dict[str, Any]
    variants: Dict[str, PreprocessingVariant] = field(default_factory=dict)

class AdvancedOpenCVEngine:
    """
    Advanced OpenCV Image Preprocessing & Enhancement Engine for INFERA.
    Handles diverse document types:
    - Handwritten prescriptions & notebooks
    - Printed documents, invoices & receipts
    - Medical reports, identity documents & tables/charts
    """

    @staticmethod
    def load_image(input_data: Union[bytes, str, np.ndarray]) -> np.ndarray:
        """Loads an image into a BGR numpy array without altering original channels."""
        if isinstance(input_data, np.ndarray):
            return input_data.copy()
        
        if isinstance(input_data, bytes):
            nparr = np.frombuffer(input_data, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError("Failed to decode image from bytes.")
            return img

        if isinstance(input_data, str):
            img = cv2.imread(input_data, cv2.IMREAD_COLOR)
            if img is None:
                raise ValueError(f"Failed to load image from path: {input_data}")
            return img

        raise TypeError(f"Unsupported image input type: {type(input_data)}")

    @staticmethod
    def to_bytes(image: np.ndarray, ext: str = ".png", quality: int = 95) -> bytes:
        """Encodes an OpenCV image to compressed bytes."""
        params = []
        if ext.lower() in [".jpg", ".jpeg"]:
            params = [cv2.IMWRITE_JPEG_QUALITY, quality]
        elif ext.lower() == ".png":
            params = [cv2.IMWRITE_PNG_COMPRESSION, 4]

        success, encoded = cv2.imencode(ext, image, params)
        if not success:
            raise ValueError(f"Failed to encode image to format {ext}")
        return encoded.tobytes()

    @staticmethod
    def to_grayscale(image: np.ndarray) -> np.ndarray:
        """Safe grayscale conversion."""
        if len(image.shape) == 2:
            return image.copy()
        return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    # -------------------------------------------------------------
    # Image Quality & Assessment Primitives
    # -------------------------------------------------------------
    @staticmethod
    @staticmethod
    def detect_blur(image: np.ndarray) -> Dict[str, Any]:
        """
        Assesses image sharpness via the Laplacian operator variance.
        Applies a gentle pre-filter to suppress false-positive sharpness from JPEG grain and wrinkled paper.
        """
        gray = AdvancedOpenCVEngine.to_grayscale(image)
        # Apply gentle bilateral filter to avoid high-frequency paper grain inflating variance
        smoothed = cv2.bilateralFilter(gray, d=5, sigmaColor=30, sigmaSpace=30)
        laplacian_var = float(cv2.Laplacian(smoothed, cv2.CV_64F).var())
        
        # Categorize
        if laplacian_var < 50.0:
            status = "severe_blur"
            score = max(5.0, laplacian_var / 50.0 * 35.0)
        elif laplacian_var < 140.0:
            status = "moderate_blur"
            score = 35.0 + (laplacian_var - 50.0) / 90.0 * 35.0
        else:
            status = "sharp"
            score = min(100.0, 70.0 + (laplacian_var - 140.0) / 360.0 * 30.0)

        return {
            "laplacian_variance": round(laplacian_var, 2),
            "status": status,
            "sharpness_score": round(score, 1),
            "is_blurry": laplacian_var < 100.0
        }

    @staticmethod
    def assess_resolution(image: np.ndarray) -> Dict[str, Any]:
        """
        Evaluates pixel count and estimated scan/print resolution.
        Includes explicit non-hallucination declaration for downstream OCR models.
        """
        h, w = image.shape[:2]
        total_pixels = w * h
        megapixels = round(total_pixels / 1_000_000.0, 2)
        min_dim = min(w, h)
        
        # Standard A4 proportions estimation: 8.27 x 11.69 inches
        est_dpi = round(min(w / 8.27, h / 11.69), 1)

        if min_dim < 600 or megapixels < 0.5:
            quality = "very_low"
            score = 30.0
        elif min_dim < 1000 or megapixels < 1.2:
            quality = "low"
            score = 60.0
        elif min_dim < 1800 or megapixels < 4.0:
            quality = "standard"
            score = 85.0
        else:
            quality = "high"
            score = 98.0

        return {
            "width": w,
            "height": h,
            "megapixels": megapixels,
            "estimated_dpi": est_dpi,
            "resolution_tier": quality,
            "score": score,
            "suitable_for_dense_ocr": min_dim >= 800,
            "optical_reconstruction_policy": "Interpolation enhances spatial feature extraction for convolution kernels without inventing or hallucinating missing handwriting strokes."
        }

    @staticmethod
    def assess_illumination(image: np.ndarray) -> Dict[str, Any]:
        """
        Analyzes lighting uniformity, shadow gradients, overexposure, and underexposure.
        """
        gray = AdvancedOpenCVEngine.to_grayscale(image)
        h, w = gray.shape[:2]

        mean_val = float(np.mean(gray))
        std_val = float(np.std(gray))

        # Check quadrant brightness variation
        mid_h, mid_w = h // 2, w // 2
        q1 = float(np.mean(gray[:mid_h, :mid_w]))
        q2 = float(np.mean(gray[:mid_h, mid_w:]))
        q3 = float(np.mean(gray[mid_h:, :mid_w]))
        q4 = float(np.mean(gray[mid_h:, mid_w:]))
        quad_diff = max(q1, q2, q3, q4) - min(q1, q2, q3, q4)

        # Shadow percentage (pixels with intensity < 60 in typical document)
        shadow_pixels = float(np.sum(gray < 60) / (h * w) * 100.0)
        overexposed_pixels = float(np.sum(gray > 250) / (h * w) * 100.0)

        is_uniform = quad_diff < 35.0 and shadow_pixels < 15.0

        return {
            "mean_luminance": round(mean_val, 1),
            "luminance_std": round(std_val, 1),
            "quadrant_variance": round(quad_diff, 1),
            "shadow_coverage_percent": round(shadow_pixels, 1),
            "overexposed_percent": round(overexposed_pixels, 1),
            "is_uniform": is_uniform,
            "has_shadows": shadow_pixels > 8.0 or quad_diff > 35.0,
            "needs_shadow_removal": shadow_pixels > 8.0 or quad_diff > 25.0
        }

    @staticmethod
    def detect_text_regions(image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Detects discrete text candidate regions and bounding boxes via morphological gradient analysis.
        Returns normalized coordinates (0.0 to 1.0) and pixel bounding boxes.
        """
        gray = AdvancedOpenCVEngine.to_grayscale(image)
        h, w = gray.shape[:2]

        # Contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Morphological gradient to highlight high-frequency text stroke edges
        grad_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        gradient = cv2.morphologyEx(enhanced, cv2.MORPH_GRADIENT, grad_kernel)

        # Otsu thresholding on gradient
        _, thresh = cv2.threshold(gradient, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

        # Morphological connect horizontally to bridge character glyphs
        kernel_w = max(15, int(w * 0.025))
        connect_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_w, 3))
        connected = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, connect_kernel)

        contours, _ = cv2.findContours(connected, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        regions: List[Dict[str, Any]] = []
        min_box_w = max(15, int(w * 0.02))
        min_box_h = max(10, int(h * 0.01))

        for cnt in contours:
            bx, by, bw, bh = cv2.boundingRect(cnt)
            if bw >= min_box_w and bh >= min_box_h and (bw * bh) < (h * w * 0.9):
                regions.append({
                    "x": round(bx / w, 4),
                    "y": round(by / h, 4),
                    "width": round(bw / w, 4),
                    "height": round(bh / h, 4),
                    "pixel_bbox": [bx, by, bw, bh],
                    "aspect_ratio": round(bw / max(bh, 1), 2)
                })

        # Sort top-to-bottom
        regions.sort(key=lambda r: (r["y"], r["x"]))
        return regions

    # -------------------------------------------------------------
    # Preprocessing Transformations
    # -------------------------------------------------------------
    @staticmethod
    def remove_shadows_and_normalize(image: np.ndarray) -> np.ndarray:
        """
        Removes non-uniform lighting gradients and camera shadows.
        Uses morphological dilation to estimate background plane and normalizes difference.
        """
        try:
            is_grayscale = len(image.shape) == 2
            planes = [image] if is_grayscale else cv2.split(image)
            result_planes = []

            for plane in planes:
                kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (7, 7))
                dilated = cv2.dilate(plane, kernel)
                bg = cv2.medianBlur(dilated, 21)
                diff = 255 - cv2.absdiff(plane, bg)
                norm = cv2.normalize(diff, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX, dtype=cv2.CV_8UC1)
                result_planes.append(norm)

            if is_grayscale:
                return result_planes[0]
            return cv2.merge(result_planes)
        except Exception as e:
            logger.warning(f"Shadow removal failed, skipping: {e}")
            return image

    @staticmethod
    def enhance_contrast_clahe(
        image: np.ndarray, 
        clip_limit: float = 2.0, 
        tile_grid_size: Tuple[int, int] = (8, 8)
    ) -> np.ndarray:
        """
        Applies Contrast Limited Adaptive Histogram Equalization.
        If color, enhances the Lightness (L) channel in LAB color space.
        """
        try:
            clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
            if len(image.shape) == 2:
                return clahe.apply(image)
            
            lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
            l, a, b = cv2.split(lab)
            l_clahe = clahe.apply(l)
            merged = cv2.merge((l_clahe, a, b))
            return cv2.cvtColor(merged, cv2.COLOR_LAB2BGR)
        except Exception as e:
            logger.warning(f"CLAHE contrast enhancement failed: {e}")
            return image

    @staticmethod
    def deskew(image: np.ndarray, max_angle: float = 45.0) -> Tuple[np.ndarray, float]:
        """
        Detects text skew angle via minimum bounding box on text pixels and rotates horizontally.
        """
        try:
            gray = AdvancedOpenCVEngine.to_grayscale(image)
            thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
            
            pts = np.column_stack(np.where(thresh > 0))
            if len(pts) < 80:
                return image, 0.0

            min_rect = cv2.minAreaRect(pts)
            angle = min_rect[-1]
            
            if angle < -45:
                angle = -(90 + angle)
            else:
                angle = -angle

            # Reject negligible tilt or extreme angles
            if abs(angle) > max_angle or abs(angle) < 0.3:
                return image, 0.0

            (h, w) = image.shape[:2]
            center = (w // 2, h // 2)
            rot_matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
            
            deskewed = cv2.warpAffine(
                image, 
                rot_matrix, 
                (w, h), 
                flags=cv2.INTER_CUBIC, 
                borderMode=cv2.BORDER_CONSTANT, 
                borderValue=(255, 255, 255) if len(image.shape) == 3 else 255
            )
            return deskewed, round(float(angle), 2)
        except Exception as e:
            logger.warning(f"Deskew failed: {e}")
            return image, 0.0

    @staticmethod
    def denoise(image: np.ndarray, method: str = "bilateral") -> np.ndarray:
        """Edge-preserving noise reduction via Bilateral filter, Gaussian, or Median."""
        try:
            if method == "bilateral":
                if len(image.shape) == 3:
                    return cv2.bilateralFilter(image, d=9, sigmaColor=75, sigmaSpace=75)
                return cv2.bilateralFilter(image, d=7, sigmaColor=50, sigmaSpace=50)
            elif method == "gaussian":
                return cv2.GaussianBlur(image, (3, 3), 0)
            elif method == "median":
                return cv2.medianBlur(image, 3)
            return image
        except Exception as e:
            logger.warning(f"Denoise failed: {e}")
            return image

    @staticmethod
    def sharpen(image: np.ndarray, strength: float = 1.3) -> np.ndarray:
        """Unsharp masking to accentuate fine handwriting and faint printed characters."""
        try:
            blurred = cv2.GaussianBlur(image, (0, 0), 2.0)
            sharpened = cv2.addWeighted(image, strength, blurred, 1.0 - strength, 0)
            return sharpened
        except Exception as e:
            logger.warning(f"Sharpen failed: {e}")
            return image

    @staticmethod
    def adaptive_binarize(image: np.ndarray, method: str = "adaptive_gaussian") -> np.ndarray:
        """Binarizes document image to clean binary high-contrast image."""
        try:
            gray = AdvancedOpenCVEngine.to_grayscale(image)
            if method == "otsu":
                _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                return binary
            return cv2.adaptiveThreshold(
                gray, 255, 
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                cv2.THRESH_BINARY, 
                15, 8
            )
        except Exception as e:
            logger.warning(f"Adaptive binarization failed: {e}")
            return AdvancedOpenCVEngine.to_grayscale(image)

    @staticmethod
    def detect_and_crop_document(image: np.ndarray) -> Tuple[np.ndarray, bool]:
        """Detects 4-corner document boundaries and applies perspective warp."""
        try:
            gray = AdvancedOpenCVEngine.to_grayscale(image)
            blurred = cv2.GaussianBlur(gray, (5, 5), 0)
            edged = cv2.Canny(blurred, 50, 150)
            
            kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
            closed = cv2.morphologyEx(edged, cv2.MORPH_CLOSE, kernel)

            contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if not contours:
                return image, False

            sorted_cnts = sorted(contours, key=cv2.contourArea, reverse=True)
            img_area = image.shape[0] * image.shape[1]

            for cnt in sorted_cnts[:5]:
                area = cv2.contourArea(cnt)
                if area < img_area * 0.22:
                    break

                peri = cv2.arcLength(cnt, True)
                approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)

                if len(approx) == 4:
                    pts = approx.reshape(4, 2)
                    rect = np.zeros((4, 2), dtype="float32")
                    s = pts.sum(axis=1)
                    rect[0] = pts[np.argmin(s)]
                    rect[2] = pts[np.argmax(s)]

                    diff = np.diff(pts, axis=1)
                    rect[1] = pts[np.argmin(diff)]
                    rect[3] = pts[np.argmax(diff)]

                    (tl, tr, br, bl) = rect
                    widthA = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
                    widthB = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
                    maxW = max(int(widthA), int(widthB))

                    heightA = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
                    heightB = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
                    maxH = max(int(heightA), int(heightB))

                    if maxW > 120 and maxH > 120:
                        dst = np.array([
                            [0, 0],
                            [maxW - 1, 0],
                            [maxW - 1, maxH - 1],
                            [0, maxH - 1]
                        ], dtype="float32")

                        M = cv2.getPerspectiveTransform(rect, dst)
                        warped = cv2.warpPerspective(image, M, (maxW, maxH))
                        return warped, True

            return image, False
        except Exception as e:
            logger.warning(f"Perspective crop failed: {e}")
            return image, False

    # -------------------------------------------------------------
    # Multi-Variant Pipeline Orchestration
    # -------------------------------------------------------------
    @classmethod
    def generate_all_variants(
        cls,
        image_data: Union[bytes, str, np.ndarray],
        ext: str = ".png"
    ) -> Dict[str, PreprocessingVariant]:
        """
        Generates distinct targeted preprocessing variants for varied downstream OCR engines:
        1. 'original': Raw untouched image
        2. 'enhanced': Deskew + Shadow Removal + CLAHE + Bilateral Denoise (Gemini / Multimodal)
        3. 'high_contrast': Aggressive CLAHE for faint handwriting / prescriptions
        4. 'binarized_otsu': Otsu global binarization for clean printed text / receipts / invoices
        5. 'binarized_adaptive': Adaptive local thresholding for shadowed handwritten notebooks
        """
        raw_img = cls.load_image(image_data)
        h, w = raw_img.shape[:2]
        variants: Dict[str, PreprocessingVariant] = {}

        # 1. Original
        variants["original"] = PreprocessingVariant(
            variant_name="original",
            description="Original image without modification",
            processed_bytes=cls.to_bytes(raw_img, ext=ext),
            dimensions={"width": w, "height": h},
            channels=3 if len(raw_img.shape) == 3 else 1,
            format=ext.lstrip(".")
        )

        # Upscale for low-resolution captures (< 700px) so downstream OCR can resolve character strokes
        if min(w, h) < 700 and max(w, h) > 0:
            scale_factor = min(3.5, max(1.5, 1000.0 / min(w, h)))
            raw_img = cv2.resize(raw_img, (int(w * scale_factor), int(h * scale_factor)), interpolation=cv2.INTER_LANCZOS4)
            h, w = raw_img.shape[:2]

        # Base deskew
        deskewed, _ = cls.deskew(raw_img)

        # 2. Enhanced (Standard)
        shadow_free = cls.remove_shadows_and_normalize(deskewed)
        clahe_enhanced = cls.enhance_contrast_clahe(shadow_free, clip_limit=2.0)
        denoised = cls.denoise(clahe_enhanced, method="bilateral")
        sharpened = cls.sharpen(denoised, strength=1.2)
        variants["enhanced"] = PreprocessingVariant(
            variant_name="enhanced",
            description="Normalized illumination, CLAHE, bilateral denoise & sharpening",
            processed_bytes=cls.to_bytes(sharpened, ext=ext),
            dimensions={"width": w, "height": h},
            channels=3 if len(sharpened.shape) == 3 else 1,
            format=ext.lstrip(".")
        )

        # 3. High Contrast (Handwriting / Prescriptions)
        high_contrast = cls.enhance_contrast_clahe(shadow_free, clip_limit=3.5)
        high_contrast_sharp = cls.sharpen(high_contrast, strength=1.4)
        variants["high_contrast"] = PreprocessingVariant(
            variant_name="high_contrast",
            description="High-contrast CLAHE optimized for faint doctor handwriting",
            processed_bytes=cls.to_bytes(high_contrast_sharp, ext=ext),
            dimensions={"width": w, "height": h},
            channels=3 if len(high_contrast_sharp.shape) == 3 else 1,
            format=ext.lstrip(".")
        )

        # 4. Binarized Otsu (Printed documents, Invoices, Receipts)
        bin_otsu = cls.adaptive_binarize(clahe_enhanced, method="otsu")
        variants["binarized_otsu"] = PreprocessingVariant(
            variant_name="binarized_otsu",
            description="Global Otsu binarization for printed text and tabular structures",
            processed_bytes=cls.to_bytes(bin_otsu, ext=ext),
            dimensions={"width": w, "height": h},
            channels=1,
            format=ext.lstrip(".")
        )

        # 5. Binarized Adaptive (Handwritten notebooks & uneven documents)
        bin_adaptive = cls.adaptive_binarize(shadow_free, method="adaptive_gaussian")
        variants["binarized_adaptive"] = PreprocessingVariant(
            variant_name="binarized_adaptive",
            description="Local adaptive Gaussian binarization for uneven lighting and notebooks",
            processed_bytes=cls.to_bytes(bin_adaptive, ext=ext),
            dimensions={"width": w, "height": h},
            channels=1,
            format=ext.lstrip(".")
        )

        # 6. Engine-Specific: For PaddleOCR (Printed Latin / Numbers)
        variants["for_paddleocr"] = PreprocessingVariant(
            variant_name="for_paddleocr",
            description="Deskewed, normalized & Otsu-binarized optimized for DBNet printed detection",
            processed_bytes=cls.to_bytes(bin_otsu, ext=ext),
            dimensions={"width": w, "height": h},
            channels=1,
            format=ext.lstrip(".")
        )

        # 7. Engine-Specific: For TrOCR (Handwritten Cursive Lines)
        # Keeps grayscale stroke gradients intact without binary clipping
        trocr_gray = cls.to_grayscale(clahe_enhanced)
        trocr_proc = cls.sharpen(trocr_gray, strength=1.3)
        variants["for_trocr"] = PreprocessingVariant(
            variant_name="for_trocr",
            description="Illumination-normalized unbinarized grayscale with edge-preserving stroke sharpening for transformer visual embeddings",
            processed_bytes=cls.to_bytes(trocr_proc, ext=ext),
            dimensions={"width": w, "height": h},
            channels=1,
            format=ext.lstrip(".")
        )

        # 8. Engine-Specific: For Indic OCR (Devanagari / Hindi Scripts)
        # Preserves Shirorekha (top hanging line) and lower Matra diacritics
        indic_gray = cls.to_grayscale(shadow_free)
        clahe_indic = cv2.createCLAHE(clipLimit=2.8, tileGridSize=(6, 6))
        indic_enhanced = clahe_indic.apply(indic_gray)
        indic_sharp = cls.sharpen(indic_enhanced, strength=1.4)
        variants["for_indic_ocr"] = PreprocessingVariant(
            variant_name="for_indic_ocr",
            description="Matra- and Shirorekha-preserving contrast enhancement tuned for Devanagari and Indic ligatures",
            processed_bytes=cls.to_bytes(indic_sharp, ext=ext),
            dimensions={"width": w, "height": h},
            channels=1,
            format=ext.lstrip(".")
        )

        # 9. Engine-Specific: For Multimodal Vision (Gemini / Ollama Vision)
        # Full 3-channel color with balanced white point and normalized illumination
        variants["for_multimodal_vision"] = PreprocessingVariant(
            variant_name="for_multimodal_vision",
            description="High-fidelity 3-channel RGB image with flattened shadows and natural color tone for multimodal clinical reasoning",
            processed_bytes=cls.to_bytes(sharpened, ext=ext),
            dimensions={"width": w, "height": h},
            channels=3 if len(sharpened.shape) == 3 else 1,
            format=ext.lstrip(".")
        )

        return variants

    @classmethod
    def preprocess_pipeline(
        cls,
        image_data: Union[bytes, str, np.ndarray],
        remove_shadows: bool = True,
        enhance_contrast: bool = True,
        deskew: bool = True,
        denoise: bool = True,
        sharpen: bool = True,
        binarize: bool = False,
        binarize_method: str = "adaptive_gaussian",
        auto_crop: bool = False,
        generate_variants: bool = False,
        auto_adaptive: bool = False,
        output_format: str = ".png"
    ) -> PreprocessingResult:
        """
        Executes complete multi-stage OpenCV preprocessing on an image,
        with optional multi-variant generation and automated adaptive selection.
        """
        orig_img = cls.load_image(image_data)
        h, w = orig_img.shape[:2]
        stages_applied = []
        angle_detected = 0.0
        cropped = False

        # Pre-flight diagnostic assessments
        pre_illum = cls.assess_illumination(orig_img)
        pre_blur = cls.detect_blur(orig_img)
        pre_res = cls.assess_resolution(orig_img)

        # Automated adaptive selection based on image characteristics
        if auto_adaptive:
            remove_shadows = pre_illum.get("needs_shadow_removal", True)
            denoise = pre_blur.get("laplacian_variance", 200) > 400 or pre_illum.get("luminance_std", 0) > 40
            sharpen = pre_blur.get("is_blurry", False) or pre_res.get("resolution_tier") in ("very_low", "low")
            deskew = True

        current = orig_img.copy()

        # Step 0: Super-Resolution / Lanczos Upscaling for low-resolution captures (< 700px)
        if min(w, h) < 700 and max(w, h) > 0:
            scale_factor = min(3.5, max(1.5, 1000.0 / min(w, h)))
            new_w = int(w * scale_factor)
            new_h = int(h * scale_factor)
            current = cv2.resize(current, (new_w, new_h), interpolation=cv2.INTER_LANCZOS4)
            stages_applied.append(f"lanczos_super_resolution_{scale_factor:.1f}x")

        # Step 1: Document Boundary Detection & Perspective Warp
        if auto_crop:
            current, cropped = cls.detect_and_crop_document(current)
            if cropped:
                stages_applied.append("perspective_crop")

        # Step 2: Automatic Deskewing
        if deskew:
            current, angle_detected = cls.deskew(current)
            if abs(angle_detected) > 0.0:
                stages_applied.append(f"deskew_{angle_detected}deg")

        # Step 3: Illumination & Shadow Normalization
        if remove_shadows:
            current = cls.remove_shadows_and_normalize(current)
            stages_applied.append("shadow_removal")

        # Step 4: CLAHE Contrast Enhancement
        if enhance_contrast:
            current = cls.enhance_contrast_clahe(current)
            stages_applied.append("clahe_contrast_enhancement")

        # Step 5: Bilateral Edge-Preserving Denoising
        if denoise:
            current = cls.denoise(current, method="bilateral")
            stages_applied.append("bilateral_denoise")

        # Step 6: Fine Stroke Sharpening
        if sharpen:
            current = cls.sharpen(current)
            stages_applied.append("stroke_sharpening")

        # Step 7: Optional Binarization
        if binarize:
            current = cls.adaptive_binarize(current, method=binarize_method)
            stages_applied.append(f"binarize_{binarize_method}")

        new_h, new_w = current.shape[:2]
        processed_bytes = cls.to_bytes(current, ext=output_format)

        # Blur, Illumination and Resolution metrics on processed image
        blur_metrics = cls.detect_blur(current)
        res_metrics = cls.assess_resolution(current)
        illum_metrics = cls.assess_illumination(current)
        text_regions = cls.detect_text_regions(current)

        metadata = {
            "opencv_version": cv2.__version__,
            "original_dimensions": {"width": w, "height": h},
            "processed_dimensions": {"width": new_w, "height": new_h},
            "skew_angle_detected": angle_detected,
            "perspective_cropped": cropped,
            "stages_applied": stages_applied,
            "is_binarized": binarize,
            "channels": 1 if len(current.shape) == 2 else current.shape[2],
            "blur_metrics": blur_metrics,
            "resolution_metrics": res_metrics,
            "illumination_metrics": illum_metrics,
            "text_regions_count": len(text_regions),
            "text_regions": text_regions[:20],
            "optical_reconstruction_policy": "Interpolation preserves spatial topology without inventing handwriting strokes."
        }

        variants = {}
        if generate_variants:
            try:
                variants = cls.generate_all_variants(orig_img, ext=output_format)
            except Exception as e:
                logger.warning(f"Variant generation failed: {e}")

        return PreprocessingResult(
            processed_bytes=processed_bytes,
            processed_image=current,
            metadata=metadata,
            variants=variants
        )

    @classmethod
    def auto_adaptive_preprocess(
        cls,
        image_data: Union[bytes, str, np.ndarray],
        output_format: str = ".png"
    ) -> PreprocessingResult:
        """
        One-stop adaptive preprocessor that dynamically assesses image defects
        and applies the targeted transformation pipeline automatically.
        """
        return cls.preprocess_pipeline(
            image_data=image_data,
            auto_adaptive=True,
            generate_variants=True,
            output_format=output_format
        )

# Backward-compatibility alias
PrescriptionPreprocessor = AdvancedOpenCVEngine
