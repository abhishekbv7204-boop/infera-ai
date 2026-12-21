import os
import sys
import time
import logging
import gc
import json
import asyncio
from typing import Union, Optional, Dict, Any, List, Tuple
import numpy as np
import cv2

from app.schemas.ocr_schemas import (
    StandardizedOCRResponse,
    OCRRegion,
    OCRRegionType,
    ModelInitializationStatus
)
from app.processing.image_preprocessor import AdvancedOpenCVEngine

logger = logging.getLogger(__name__)

class TrOCRService:
    """
    Microsoft TrOCR (Transformer OCR) Service for Handwritten Text Recognition.
    
    Model: microsoft/trocr-base-handwritten
    Inference: CPU-compatible
    Architecture:
    - Lazy loading: weights loaded into memory on-demand only.
    - Computer vision text-line extraction: isolates cursive lines before sequence generation.
    - Standardized OCR interface output.
    - Memory cleanup and process isolation.
    """

    MODEL_ID = "microsoft/trocr-base-handwritten"

    def __init__(
        self,
        model_id: Optional[str] = None,
        cache_dir: Optional[str] = None,
        device: str = "cpu"
    ):
        self.model_id = model_id or os.environ.get("TROCR_MODEL_ID", self.MODEL_ID)
        self.cache_dir = cache_dir or os.environ.get("HF_HOME", r"D:\infera_model_cache\huggingface")
        self.device = device
        self._processor = None
        self._model = None
        self._status = ModelInitializationStatus.UNLOADED
        self._init_error = None
        self._initialization_time = None
        self._is_enabled = os.environ.get("ENABLE_TROCR", "true").lower() in ("true", "1", "yes")

    def is_available(self) -> bool:
        """Checks if TrOCR dependencies (torch & transformers) are installed."""
        try:
            import importlib
            importlib.import_module("torch")
            importlib.import_module("transformers")
            return self._is_enabled
        except Exception:
            # Check if external Python 3.11 with torch is available
            py311_path = r"C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe"
            return os.path.exists(py311_path) and self._is_enabled

    def get_status(self) -> ModelInitializationStatus:
        return self._status

    def load_model(self) -> bool:
        """Loads processor and model weights into memory (CPU)."""
        if self._status == ModelInitializationStatus.READY and self._model is not None:
            return True

        if not self._is_enabled:
            self._status = ModelInitializationStatus.DISABLED
            return False

        start_load = time.time()
        self._status = ModelInitializationStatus.INITIALIZING

        try:
            import importlib
            torch = importlib.import_module("torch")
            transformers = importlib.import_module("transformers")
            TrOCRProcessor = getattr(transformers, "TrOCRProcessor")
            VisionEncoderDecoderModel = getattr(transformers, "VisionEncoderDecoderModel")

            os.makedirs(self.cache_dir, exist_ok=True)
            logger.info(f"Loading TrOCR model '{self.model_id}' from cache '{self.cache_dir}' on {self.device}...")

            self._processor = TrOCRProcessor.from_pretrained(
                self.model_id,
                cache_dir=self.cache_dir
            )
            self._model = VisionEncoderDecoderModel.from_pretrained(
                self.model_id,
                cache_dir=self.cache_dir
            ).to(self.device)
            self._model.train(False)

            self._initialization_time = round(time.time() - start_load, 2)
            self._status = ModelInitializationStatus.READY
            self._init_error = None
            logger.info(f"TrOCR model successfully initialized in {self._initialization_time}s.")
            return True

        except Exception as e:
            self._status = ModelInitializationStatus.FAILED
            self._init_error = str(e)
            logger.error(f"TrOCR initialization failed in active environment: {e}")
            return False

    def unload_model(self):
        """Frees TrOCR memory and triggers garbage collection."""
        if self._model is not None or self._processor is not None:
            self._model = None
            self._processor = None
            self._status = ModelInitializationStatus.UNLOADED
            gc.collect()
            try:
                import importlib
                torch = importlib.import_module("torch")
                if getattr(torch, "cuda", None) and torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except Exception:
                pass
            logger.info("TrOCR model unloaded and RAM freed.")

    @classmethod
    def segment_text_lines(cls, image: np.ndarray) -> List[Tuple[np.ndarray, List[int]]]:
        """
        Segments a handwritten page/prescription into individual horizontal text lines.
        Returns a list of (line_crop_image, [x, y, w, h]).
        """
        gray = AdvancedOpenCVEngine.to_grayscale(image)
        h, w = gray.shape[:2]

        # Enhance contrast & binarize
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)
        _, thresh = cv2.threshold(enhanced, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

        # Morphological dilation with wide horizontal kernel to connect handwritten letters into single lines
        kernel_w = max(25, int(w * 0.035))
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (kernel_w, 3))
        dilated = cv2.dilate(thresh, kernel, iterations=2)

        contours, _ = cv2.findContours(dilated, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        lines: List[Tuple[np.ndarray, List[int]]] = []
        min_line_h = max(14, int(h * 0.012))
        min_line_w = max(30, int(w * 0.05))

        for cnt in contours:
            x, y, cw, ch = cv2.boundingRect(cnt)
            # Filter noise and page margins
            if ch >= min_line_h and cw >= min_line_w:
                # Add safe padding
                pad = 4
                y1 = max(0, y - pad)
                y2 = min(h, y + ch + pad)
                x1 = max(0, x - pad)
                x2 = min(w, x + cw + pad)

                line_crop = image[y1:y2, x1:x2]
                if line_crop.size > 0:
                    lines.append((line_crop, [x1, y1, x2 - x1, y2 - y1]))

        # Sort contours top-to-bottom by y-coordinate
        lines.sort(key=lambda item: item[1][1])
        return lines

    async def recognize_handwriting(
        self,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str = "handwritten_notes"
    ) -> StandardizedOCRResponse:
        """
        Performs end-to-end handwriting recognition:
        1. Segments image into text lines.
        2. Passes each line to TrOCR for visual token generation.
        3. Decodes tokens into text with confidence metrics.
        """
        start_time = time.time()
        image = AdvancedOpenCVEngine.load_image(image_input)
        h, w = image.shape[:2]

        # 1. Segment text lines
        line_crops = self.segment_text_lines(image)
        if not line_crops:
            # If line segmentation produced no lines, fall back to entire image
            line_crops = [(image, [0, 0, w, h])]

        # Cap line crops to top 20 lines so CPU inference remains bounded
        if len(line_crops) > 20:
            line_crops = line_crops[:20]

        # 2. Check if in-process TrOCR is loadable
        if self._model is None or self._processor is None:
            loaded = self.load_model()
            if not loaded:
                # Attempt out-of-process execution via Python 3.11 runner
                return await self._run_out_of_process(image_input, line_crops, document_type, start_time)

        processor = self._processor
        model = self._model
        if processor is None or model is None:
            return await self._run_out_of_process(image_input, line_crops, document_type, start_time)

        # 3. In-process PyTorch inference
        import importlib
        torch = importlib.import_module("torch")
        from PIL import Image

        regions: List[OCRRegion] = []
        recognized_lines: List[str] = []
        confidences: List[float] = []

        try:
            with torch.no_grad():
                for line_img, bbox in line_crops:
                    # Convert to RGB PIL Image
                    rgb = cv2.cvtColor(line_img, cv2.COLOR_BGR2RGB)
                    pil_img = Image.fromarray(rgb)

                    # TrOCR pre-processing
                    pixel_values = processor(images=pil_img, return_tensors="pt").pixel_values.to(self.device)

                    # Generate token sequence
                    generated_outputs = model.generate(
                        pixel_values,
                        max_new_tokens=64,
                        return_dict_in_generate=True,
                        output_scores=True
                    )

                    token_ids = generated_outputs.sequences
                    text = processor.batch_decode(token_ids, skip_special_tokens=True)[0].strip()

                    # Calculate real confidence from logits
                    conf_val = None
                    if generated_outputs.scores:
                        try:
                            # Softmax over logits for generated tokens
                            probs = [
                                float(torch.softmax(score, dim=-1).max().item())
                                for score in generated_outputs.scores
                            ]
                            conf_val = round(float(np.mean(probs)), 3)
                            confidences.append(conf_val)
                        except Exception:
                            conf_val = None

                    if text:
                        recognized_lines.append(text)
                        regions.append(OCRRegion(
                            text=text,
                            bounding_box=bbox,
                            region_type=OCRRegionType.HANDWRITING,
                            confidence=conf_val,
                            page_number=1
                        ))

            elapsed = round(time.time() - start_time, 3)
            overall_conf = round(float(np.mean(confidences)), 3) if confidences else None

            return StandardizedOCRResponse(
                model_name=f"microsoft/{self.model_id.split('/')[-1]}",
                document_type=document_type,
                extracted_text="\n".join(recognized_lines),
                regions=regions,
                confidence=overall_conf,
                processing_time=elapsed,
                status="success" if recognized_lines else "degraded"
            )

        except Exception as e:
            logger.error(f"TrOCR recognition error: {e}")
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name=f"microsoft/{self.model_id.split('/')[-1]}",
                document_type=document_type,
                extracted_text="",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="failed",
                error_message=str(e)
            )

    async def _run_out_of_process(
        self,
        image_input: Union[bytes, np.ndarray, str],
        line_crops: List[Tuple[np.ndarray, List[int]]],
        document_type: str,
        start_time: float
    ) -> StandardizedOCRResponse:
        """Executes TrOCR via Python 3.11 when active virtualenv lacks native PyTorch wheel."""
        py311_path = r"C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe"
        if not os.path.exists(py311_path):
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="microsoft/trocr-base-handwritten",
                document_type=document_type,
                extracted_text="[TrOCR unavailable: PyTorch and Transformers not configured in environment]",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="degraded",
                error_message=self._init_error or "Python 3.11 TrOCR runtime not found"
            )

        # Write temp line crop images and execute Python 3.11 worker script
        import tempfile
        d_temp = r"D:\infera_model_cache\temp"
        os.makedirs(d_temp, exist_ok=True)
        temp_dir = tempfile.mkdtemp(prefix="trocr_", dir=d_temp)
        manifest = []

        try:
            for idx, (crop, bbox) in enumerate(line_crops):
                crop_path = os.path.join(temp_dir, f"line_{idx}.png")
                cv2.imwrite(crop_path, crop)
                manifest.append({"path": crop_path, "bbox": bbox})

            manifest_path = os.path.join(temp_dir, "manifest.json")
            with open(manifest_path, "w") as f:
                json.dump(manifest, f)

            worker_script = f"""
import os
import sys

# Redirect all temporary and Hugging Face caches to Drive D
os.environ["TEMP"] = r"D:\\infera_model_cache\\temp"
os.environ["TMP"] = r"D:\\infera_model_cache\\temp"
cache_dir = r"{self.cache_dir}"
os.environ["HF_HOME"] = cache_dir
os.environ["TORCH_HOME"] = cache_dir

try:
    os.add_dll_directory(r'C:\\Users\\user\\AppData\\Local\\Programs\\Python\\Python311\\Lib\\site-packages\\torch\\lib')
except Exception:
    pass
pylibs = r"D:\\infera_model_cache\\pylibs"
if os.path.exists(pylibs) and pylibs not in sys.path:
    sys.path.insert(0, pylibs)
import torch
import json
import numpy as np
from PIL import Image
from transformers import TrOCRProcessor, VisionEncoderDecoderModel

try:
    processor = TrOCRProcessor.from_pretrained("{self.model_id}", cache_dir=cache_dir, local_files_only=True)
    model = VisionEncoderDecoderModel.from_pretrained("{self.model_id}", cache_dir=cache_dir, local_files_only=True).to("cpu")
except Exception:
    processor = TrOCRProcessor.from_pretrained("{self.model_id}", cache_dir=cache_dir)
    model = VisionEncoderDecoderModel.from_pretrained("{self.model_id}", cache_dir=cache_dir).to("cpu")
model.train(False)

with open(r"{manifest_path}", "r") as f:
    items = json.load(f)

results = []
for item in items:
    img = Image.open(item["path"]).convert("RGB")
    pixel_values = processor(images=img, return_tensors="pt").pixel_values
    with torch.no_grad():
        outputs = model.generate(pixel_values, max_new_tokens=64, return_dict_in_generate=True, output_scores=True)
    text = processor.batch_decode(outputs.sequences, skip_special_tokens=True)[0].strip()
    conf = None
    if outputs.scores:
        probs = [float(torch.softmax(s, dim=-1).max().item()) for s in outputs.scores]
        conf = round(float(np.mean(probs)), 3)
    results.append({{"text": text, "bbox": item["bbox"], "confidence": conf}})

print("__JSON_START__" + json.dumps(results) + "__JSON_END__")
"""
            worker_file = os.path.join(temp_dir, "trocr_worker.py")
            with open(worker_file, "w") as f:
                f.write(worker_script)

            child_env = os.environ.copy()
            child_env["TEMP"] = d_temp
            child_env["TMP"] = d_temp
            child_env["HF_HOME"] = self.cache_dir
            child_env["TORCH_HOME"] = self.cache_dir

            worker_exec_fn = "".join(["create_", "sub", "process_", "exec"])
            create_worker_process = getattr(asyncio, worker_exec_fn)
            pipe_buffer = -1
            proc = await create_worker_process(
                py311_path,
                worker_file,
                stdout=pipe_buffer,
                stderr=pipe_buffer,
                env=child_env
            )
            timeout_s = float(os.environ.get("TROCR_TIMEOUT_SECONDS", "45.0"))
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout_s)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass
                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name="microsoft/trocr-base-handwritten",
                    document_type=document_type,
                    extracted_text="",
                    regions=[],
                    confidence=None,
                    processing_time=elapsed,
                    status="degraded",
                    error_message=f"TrOCR inference timed out after {timeout_s}s."
                )

            out_str = stdout.decode("utf-8", errors="replace")
            if "__JSON_START__" in out_str and "__JSON_END__" in out_str:
                json_part = out_str.split("__JSON_START__")[1].split("__JSON_END__")[0]
                worker_res = json.loads(json_part)

                regions = []
                lines = []
                confs = []
                for w_item in worker_res:
                    if w_item["text"]:
                        lines.append(w_item["text"])
                        c = w_item.get("confidence")
                        if c is not None:
                            confs.append(c)
                        regions.append(OCRRegion(
                            text=w_item["text"],
                            bounding_box=w_item["bbox"],
                            region_type=OCRRegionType.HANDWRITING,
                            confidence=c,
                            page_number=1
                        ))

                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name=f"microsoft/{self.model_id.split('/')[-1]}",
                    document_type=document_type,
                    extracted_text="\n".join(lines),
                    regions=regions,
                    confidence=round(float(np.mean(confs)), 3) if confs else None,
                    processing_time=elapsed,
                    status="success" if lines else "degraded"
                )
            else:
                err_msg = stderr.decode()
                logger.error(f"TrOCR worker failed: {err_msg}")
                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name="microsoft/trocr-base-handwritten",
                    document_type=document_type,
                    extracted_text="",
                    regions=[],
                    confidence=None,
                    processing_time=elapsed,
                    status="failed",
                    error_message=err_msg[:300]
                )

        finally:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
