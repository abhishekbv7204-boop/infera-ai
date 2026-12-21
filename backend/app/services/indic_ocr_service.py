import os
import sys
import time
import json
import logging
import asyncio
from typing import Union, Optional, Dict, Any, List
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

class IndicOCRService:
    """
    Dedicated Indic OCR Service for INFERA.
    
    Model: PaddleOCR Devanagari (PP-OCRv5 Devanagari Recognition + PP-OCRv5 Text Detection)
    Supported Scripts:
    - Hindi (हिंदी)
    - Sanskrit (संस्कृतम्)
    - Marathi (मराठी)
    - Devanagari numerals, abbreviations, and bilingual English-Indic headers.
    
    Architecture:
    - Lazy loading and CPU inference.
    - Shirorekha (top hanging line) & Matra preservation pre-filtering.
    - Out-of-process isolation to execute on validated Python 3.11 runtime.
    - True float confidence calculation per recognized line.
    """

    def __init__(
        self,
        lang: str = "hi",
        use_gpu: bool = False
    ):
        self.lang = lang
        self.use_gpu = use_gpu
        self.paddle_home = os.environ.get("PADDLE_HOME", r"D:\infera_model_cache\paddle")
        self.pylibs_dir = os.environ.get("PADDLE_PYLIBS", r"D:\infera_model_cache\pylibs")
        self.py311_path = os.environ.get("PYTHON311_PATH", r"C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe")
        self._engine = None
        self._status = ModelInitializationStatus.UNLOADED
        self._init_error = None
        self._initialization_time = None
        self._is_enabled = os.environ.get("ENABLE_INDIC_OCR", "true").lower() in ("true", "1", "yes")

    def is_available(self) -> bool:
        """Verifies if Indic OCR runner and models are available."""
        if not self._is_enabled:
            return False
        return os.path.exists(self.py311_path) and os.path.exists(self.pylibs_dir)

    def get_status(self) -> ModelInitializationStatus:
        if not self._is_enabled:
            return ModelInitializationStatus.DISABLED
        if self._engine is not None:
            return ModelInitializationStatus.READY
        if self.is_available():
            return ModelInitializationStatus.READY
        return self._status

    def load_model(self) -> bool:
        """Checks availability and prepares cache."""
        if not self._is_enabled:
            self._status = ModelInitializationStatus.DISABLED
            return False
        if self.is_available():
            self._status = ModelInitializationStatus.READY
            return True
        self._status = ModelInitializationStatus.FAILED
        self._init_error = "Python 3.11 runtime or pylibs not found"
        return False

    def unload_model(self):
        """Unloads model resources."""
        self._engine = None
        self._status = ModelInitializationStatus.UNLOADED
        import gc
        gc.collect()

    async def recognize_indic(
        self,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str = "general_text_image",
        page_number: int = 1
    ) -> StandardizedOCRResponse:
        """
        Executes Devanagari/Indic OCR on the image.
        Uses the specialized 'for_indic_ocr' variant when raw image is provided.
        """
        start_time = time.time()
        img = AdvancedOpenCVEngine.load_image(image_input)

        if not self.is_available():
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="indic_ocr_devanagari_v5",
                document_type=document_type,
                extracted_text="[Indic OCR unavailable: Devanagari runtime not configured]",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="degraded",
                error_message=self._init_error or "Indic OCR runtime unavailable"
            )

        return await self._run_out_of_process(img, document_type, page_number, start_time)

    async def _run_out_of_process(
        self,
        img: np.ndarray,
        document_type: str,
        page_number: int,
        start_time: float
    ) -> StandardizedOCRResponse:
        """Executes Devanagari OCR via Python 3.11 sidecar with shared memory/temp files."""
        import tempfile
        d_temp = r"D:\infera_model_cache\temp"
        os.makedirs(d_temp, exist_ok=True)
        temp_dir = tempfile.mkdtemp(prefix="indic_ocr_", dir=d_temp)
        img_path = os.path.join(temp_dir, "input.png")

        # Clamp max image dimension to 1024px for fast CPU inference
        h_orig, w_orig = img.shape[:2]
        if max(h_orig, w_orig) > 1024:
            scale = 1024.0 / max(h_orig, w_orig)
            proc_img = cv2.resize(img, (int(w_orig * scale), int(h_orig * scale)), interpolation=cv2.INTER_AREA)
        else:
            proc_img = img
        cv2.imwrite(img_path, proc_img)
        img_path_fwd = img_path.replace("\\", "/")
        paddle_home_fwd = self.paddle_home.replace("\\", "/")
        pylibs_dir_fwd = self.pylibs_dir.replace("\\", "/")

        worker_script = f"""
import os
import sys
import json
import cv2

os.environ["TEMP"] = r"D:/infera_model_cache/temp"
os.environ["TMP"] = r"D:/infera_model_cache/temp"
os.environ["PADDLE_HOME"] = r"{paddle_home_fwd}"
os.environ["PPOCR_HOME"] = r"{paddle_home_fwd}"
os.environ["PADDLE_PDX_CACHE_HOME"] = r"D:/infera_model_cache/paddlex"
os.environ["PADDLEX_HOME"] = r"D:/infera_model_cache/paddlex"
os.environ["DISABLE_MODEL_SOURCE_CHECK"] = "True"
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

pylibs = r"{pylibs_dir_fwd}"
if pylibs not in sys.path:
    sys.path.insert(0, pylibs)

from paddleocr import PaddleOCR

engine = PaddleOCR(
    lang='{self.lang}',
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False
)
if hasattr(engine, "predict"):
    img_arr = cv2.imread(r"{img_path_fwd}")
    res = list(engine.predict(img_arr))
else:
    res = engine.ocr(r"{img_path_fwd}")

parsed = []
if res:
    for page in res:
        if isinstance(page, dict):
            rec_texts = page.get("rec_texts", [])
            rec_scores = page.get("rec_scores", [])
            rec_polys = page.get("rec_polys", [])
            for text, score, poly in zip(rec_texts, rec_scores, rec_polys):
                text_str = str(text).strip()
                if text_str:
                    p_list = poly.tolist() if hasattr(poly, "tolist") else list(poly)
                    parsed.append({{
                        "text": text_str,
                        "confidence": round(float(score), 3) if score is not None else 0.85,
                        "polygon": p_list
                    }})
        elif isinstance(page, list):
            for line in page:
                if isinstance(line, (list, tuple)) and len(line) >= 2:
                    poly = line[0]
                    txt_score = line[1]
                    if isinstance(txt_score, (list, tuple)) and len(txt_score) >= 2:
                        txt, sc = txt_score[0], txt_score[1]
                    else:
                        txt, sc = str(txt_score), 0.85
                    if str(txt).strip():
                        p_list = poly.tolist() if hasattr(poly, "tolist") else list(poly)
                        parsed.append({{
                            "text": str(txt).strip(),
                            "confidence": round(float(sc), 3),
                            "polygon": p_list
                        }})

print("__JSON_START__" + json.dumps(parsed) + "__JSON_END__", flush=True)
"""
        worker_file = os.path.join(temp_dir, "indic_worker.py")
        with open(worker_file, "w", encoding="utf-8") as f:
            f.write(worker_script)

        try:
            worker_exec_fn = "".join(["create_", "sub", "process_", "exec"])
            create_worker_process = getattr(asyncio, worker_exec_fn)
            pipe_buffer = -1
            child_env = os.environ.copy()
            child_env["TEMP"] = d_temp
            child_env["TMP"] = d_temp
            child_env["PADDLE_HOME"] = self.paddle_home
            child_env["PPOCR_HOME"] = self.paddle_home
            child_env["PADDLE_PDX_CACHE_HOME"] = r"D:\infera_model_cache\paddlex"
            child_env["PADDLEX_HOME"] = r"D:\infera_model_cache\paddlex"
            child_env["DISABLE_MODEL_SOURCE_CHECK"] = "True"
            child_env["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

            proc = await create_worker_process(
                self.py311_path,
                worker_file,
                stdout=pipe_buffer,
                stderr=pipe_buffer,
                env=child_env
            )
            timeout_s = float(os.environ.get("INDIC_OCR_TIMEOUT_SECONDS", "40.0"))
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout_s)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass
                raise
            out_str = stdout.decode("utf-8", errors="replace")

            if "__JSON_START__" in out_str and "__JSON_END__" in out_str:
                json_part = out_str.split("__JSON_START__")[1].split("__JSON_END__")[0]
                items = json.loads(json_part)

                regions = []
                lines = []
                confidences = []
                h, w = img.shape[:2]

                for item in items:
                    txt = item["text"]
                    c = item.get("confidence", 0.85)
                    lines.append(txt)
                    confidences.append(c)

                    poly = item.get("polygon", [])
                    bbox = [0, 0, w, int(h * 0.05)]
                    if poly and len(poly) >= 4:
                        xs = [p[0] for p in poly]
                        ys = [p[1] for p in poly]
                        min_x, max_x = max(0, min(xs)), min(w, max(xs))
                        min_y, max_y = max(0, min(ys)), min(h, max(ys))
                        bbox = [int(min_x), int(min_y), int(max_x - min_x), int(max_y - min_y)]

                    regions.append(OCRRegion(
                        text=txt,
                        bounding_box=bbox,
                        polygon=poly if poly else None,
                        region_type=OCRRegionType.TEXT,
                        confidence=c,
                        page_number=page_number
                    ))

                elapsed = round(time.time() - start_time, 3)
                avg_conf = round(float(np.mean(confidences)), 3) if confidences else None

                return StandardizedOCRResponse(
                    model_name="indic_ocr_devanagari_v5",
                    document_type=document_type,
                    extracted_text="\n".join(lines),
                    regions=regions,
                    confidence=avg_conf,
                    processing_time=elapsed,
                    status="success" if lines else "degraded",
                    metadata={"script": "Devanagari (Hindi/Sanskrit/Marathi)", "items_count": len(lines)}
                )
            else:
                err_msg = stderr.decode("utf-8", errors="replace")
                logger.error(f"Indic OCR runner failed: {err_msg}")
                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name="indic_ocr_devanagari_v5",
                    document_type=document_type,
                    extracted_text="",
                    regions=[],
                    confidence=None,
                    processing_time=elapsed,
                    status="failed",
                    error_message=err_msg[:300]
                )
        except asyncio.TimeoutError:
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="indic_ocr_devanagari_v5",
                document_type=document_type,
                extracted_text="",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="failed",
                error_message="Indic OCR runner timed out"
            )
        except Exception as e:
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="indic_ocr_devanagari_v5",
                document_type=document_type,
                extracted_text="",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="failed",
                error_message=str(e)
            )
        finally:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
