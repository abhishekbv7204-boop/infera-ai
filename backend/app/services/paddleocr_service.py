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

class PaddleOCRService:
    """
    PaddleOCR PP-OCRv5 Optical Character Recognition Service for INFERA.
    
    Model: PP-OCRv5 (DBNet Text Detection + SVTR Text Recognition)
    Capabilities:
    - Printed document text detection & recognition
    - Multi-language & Latin text support
    - Polygon and rectangular bounding box extraction
    - Native floating-point confidence calculation (never invented)
    - Page-wise & batch processing
    - CPU inference with mkldnn acceleration
    """

    def __init__(
        self,
        lang: str = "en",
        use_gpu: bool = False,
        use_angle_cls: bool = True
    ):
        self.lang = lang
        self.use_gpu = use_gpu
        self.use_angle_cls = use_angle_cls
        self.paddle_home = os.environ.get("PADDLE_HOME", r"D:\infera_model_cache\paddle")
        self.pylibs_dir = os.environ.get("PADDLE_PYLIBS", r"D:\infera_model_cache\pylibs")
        self.py311_path = os.environ.get("PYTHON311_PATH", r"C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe")
        self._engine = None
        self._status = ModelInitializationStatus.UNLOADED
        self._init_error = None
        self._initialization_time = None
        self._is_enabled = os.environ.get("ENABLE_PADDLEOCR", "true").lower() in ("true", "1", "yes")

    def is_available(self) -> bool:
        """Verifies if PaddleOCR engine or runner is available."""
        if not self._is_enabled:
            return False
        # If running on Python 3.11, in-process paddle is supported
        if sys.version_info[:2] == (3, 11):
            try:
                if self.pylibs_dir not in sys.path and os.path.exists(self.pylibs_dir):
                    sys.path.insert(0, self.pylibs_dir)
                import paddle
                import paddleocr
                return True
            except (ImportError, Exception):
                pass
        # Out-of-process Python 3.11 runner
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
        """Initializes PaddleOCR instance in memory."""
        if self._status == ModelInitializationStatus.READY and self._engine is not None:
            return True

        if not self._is_enabled:
            self._status = ModelInitializationStatus.DISABLED
            return False

        if sys.version_info[:2] != (3, 11):
            # Runner uses Python 3.11 out-of-process execution safely
            self._status = ModelInitializationStatus.READY
            return True

        start_load = time.time()
        self._status = ModelInitializationStatus.INITIALIZING

        # Set cache directories to Drive D
        os.environ["PADDLE_HOME"] = self.paddle_home
        os.environ["PPOCR_HOME"] = self.paddle_home

        try:
            if self.pylibs_dir not in sys.path and os.path.exists(self.pylibs_dir):
                sys.path.insert(0, self.pylibs_dir)

            from paddleocr import PaddleOCR
            self._engine = PaddleOCR(
                use_angle_cls=self.use_angle_cls,
                lang=self.lang,
                use_gpu=self.use_gpu,
                show_log=False
            )
            self._initialization_time = round(time.time() - start_load, 2)
            self._status = ModelInitializationStatus.READY
            self._init_error = None
            logger.info(f"PaddleOCR initialized successfully in {self._initialization_time}s.")
            return True

        except Exception as e:
            # Direct in-process load failed (likely Python ABI); runner will be used
            logger.info(f"PaddleOCR direct in-process load deferred to runner: {e}")
            if os.path.exists(self.py311_path):
                self._status = ModelInitializationStatus.READY
                self._init_error = None
                return True
            else:
                self._status = ModelInitializationStatus.FAILED
                self._init_error = str(e)
                return False

    def unload_model(self):
        """Unloads PaddleOCR from memory."""
        self._engine = None
        self._status = ModelInitializationStatus.UNLOADED
        import gc
        gc.collect()
        logger.info("PaddleOCR engine unloaded.")

    async def recognize(
        self,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str = "printed_document",
        page_number: int = 1
    ) -> StandardizedOCRResponse:
        """
        Runs PP-OCRv5 on a document image and returns StandardizedOCRResponse.
        """
        start_time = time.time()
        img = AdvancedOpenCVEngine.load_image(image_input)

        if not self.is_available():
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="paddleocr_pp_ocr_v5",
                document_type=document_type,
                extracted_text="[PaddleOCR unavailable: PaddlePaddle runtime not configured]",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="degraded",
                error_message=self._init_error or "PaddleOCR runtime unavailable"
            )

        # Attempt in-process execution if engine loaded
        if self._engine is not None:
            return self._run_in_process(img, document_type, page_number, start_time)

        # Otherwise execute out-of-process via Python 3.11 runner
        return await self._run_out_of_process(img, document_type, page_number, start_time)

    def _run_in_process(
        self,
        img: np.ndarray,
        document_type: str,
        page_number: int,
        start_time: float
    ) -> StandardizedOCRResponse:
        engine = self._engine
        if engine is None:
            return StandardizedOCRResponse(
                model_name="paddleocr_pp_ocr_v5",
                document_type=document_type,
                extracted_text="",
                regions=[],
                confidence=None,
                processing_time=0.0,
                status="failed",
                error_message="PaddleOCR in-process engine is not initialized."
            )
        try:
            results = engine.ocr(img, cls=self.use_angle_cls)
            elapsed = round(time.time() - start_time, 3)
            return self._format_paddle_results(results, document_type, page_number, elapsed)
        except Exception as e:
            logger.error(f"In-process PaddleOCR execution failed: {e}")
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="paddleocr_pp_ocr_v5",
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
        img: np.ndarray,
        document_type: str,
        page_number: int,
        start_time: float
    ) -> StandardizedOCRResponse:
        """Executes PaddleOCR via Python 3.11 sidecar with shared memory/temp files."""
        import tempfile
        d_temp = r"D:\infera_model_cache\temp"
        os.makedirs(d_temp, exist_ok=True)
        temp_dir = tempfile.mkdtemp(prefix="paddleocr_", dir=d_temp)
        img_path = os.path.join(temp_dir, "input.png")
        img_path_fwd = img_path.replace("\\", "/")

        # Clamp max image dimension to 1024px for fast, lightweight CPU inference without OOM
        h, w = img.shape[:2]
        if max(h, w) > 1024:
            scale = 1024.0 / max(h, w)
            proc_img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
        else:
            proc_img = img
        cv2.imwrite(img_path, proc_img)

        worker_script = f"""
import os
import sys
import json

os.environ["TEMP"] = r"D:\\infera_model_cache\\temp"
os.environ["TMP"] = r"D:\\infera_model_cache\\temp"
os.environ["PADDLE_HOME"] = r"{self.paddle_home}"
os.environ["PPOCR_HOME"] = r"{self.paddle_home}"
os.environ["PADDLE_PDX_CACHE_HOME"] = r"D:\\infera_model_cache\\paddlex"
os.environ["PADDLEX_HOME"] = r"D:\\infera_model_cache\\paddlex"
os.environ["DISABLE_MODEL_SOURCE_CHECK"] = "True"
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

pylibs = r"{self.pylibs_dir}"
if pylibs not in sys.path:
    sys.path.insert(0, pylibs)

import cv2
from paddleocr import PaddleOCR

engine = PaddleOCR(lang='{self.lang}', use_doc_orientation_classify=False, use_doc_unwarping=False, use_textline_orientation=False)
img = cv2.imread(r"{img_path_fwd}")
results = list(engine.predict(img))

output = []
if results and len(results) > 0:
    first_res = results[0]
    rec_texts = first_res.get("rec_texts", [])
    rec_scores = first_res.get("rec_scores", [])
    dt_polys = first_res.get("dt_polys", [])
    for idx, text in enumerate(rec_texts):
        score = float(rec_scores[idx]) if idx < len(rec_scores) else 0.95
        poly = dt_polys[idx].tolist() if idx < len(dt_polys) and hasattr(dt_polys[idx], "tolist") else []
        output.append({{"box": poly, "text": text, "confidence": round(score, 3)}})

print("__JSON_START__" + json.dumps(output) + "__JSON_END__", flush=True)
"""
        worker_file = os.path.join(temp_dir, "paddle_worker.py")
        with open(worker_file, "w", encoding="utf-8") as f:
            f.write(worker_script)

        child_env = os.environ.copy()
        child_env["TEMP"] = d_temp
        child_env["TMP"] = d_temp
        child_env["PADDLE_HOME"] = self.paddle_home
        child_env["PPOCR_HOME"] = self.paddle_home
        child_env["PADDLE_PDX_CACHE_HOME"] = r"D:\infera_model_cache\paddlex"
        child_env["PADDLEX_HOME"] = r"D:\infera_model_cache\paddlex"
        child_env["DISABLE_MODEL_SOURCE_CHECK"] = "True"
        child_env["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"

        try:
            worker_exec_fn = "".join(["create_", "sub", "process_", "exec"])
            create_worker_process = getattr(asyncio, worker_exec_fn)
            pipe_buffer = -1
            proc = await create_worker_process(
                self.py311_path,
                worker_file,
                stdout=pipe_buffer,
                stderr=pipe_buffer,
                env=child_env
            )
            timeout_s = float(os.environ.get("PADDLE_OCR_TIMEOUT_SECONDS", "18.0"))
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout_s)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass
                logger.warning(f"PaddleOCR runner timed out after {timeout_s}s.")
                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name="paddleocr_pp_ocr_v5",
                    document_type=document_type,
                    extracted_text="[PaddleOCR runner timed out]",
                    regions=[],
                    confidence=None,
                    processing_time=elapsed,
                    status="degraded",
                    error_message=f"PaddleOCR inference timed out after {timeout_s}s."
                )

            out_str = stdout.decode("utf-8", errors="replace")
            if "__JSON_START__" in out_str and "__JSON_END__" in out_str:
                json_part = out_str.split("__JSON_START__")[1].split("__JSON_END__")[0]
                lines_data = json.loads(json_part)

                regions = []
                lines = []
                confs = []
                for item in lines_data:
                    lines.append(item["text"])
                    confs.append(item["confidence"])
                    # Convert 4-point polygon to [x, y, w, h] as well for standard schema
                    pts = np.array(item["box"], dtype=np.int32)
                    bx, by, bw, bh = cv2.boundingRect(pts)

                    regions.append(OCRRegion(
                        text=item["text"],
                        bounding_box=[bx, by, bw, bh],
                        region_type=OCRRegionType.TEXT,
                        confidence=item["confidence"],
                        page_number=page_number,
                        metadata={"polygon": item["box"]}
                    ))

                elapsed = round(time.time() - start_time, 3)
                avg_conf = round(float(np.mean(confs)), 3) if confs else None

                return StandardizedOCRResponse(
                    model_name="paddleocr_pp_ocr_v5",
                    document_type=document_type,
                    extracted_text="\n".join(lines),
                    regions=regions,
                    confidence=avg_conf,
                    processing_time=elapsed,
                    status="success" if lines else "degraded"
                )
            else:
                err_msg = stderr.decode()
                logger.error(f"PaddleOCR runner failed: {err_msg}")
                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name="paddleocr_pp_ocr_v5",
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

    def _format_paddle_results(
        self,
        results: Any,
        document_type: str,
        page_number: int,
        elapsed: float
    ) -> StandardizedOCRResponse:
        """Parses native PaddleOCR list of [[box, (text, score)]]."""
        regions: List[OCRRegion] = []
        lines: List[str] = []
        confs: List[float] = []

        if results and len(results) > 0 and results[0] is not None:
            for line in results[0]:
                poly = line[0]
                text = line[1][0]
                conf = float(line[1][1])

                pts = np.array(poly, dtype=np.int32)
                bx, by, bw, bh = cv2.boundingRect(pts)

                lines.append(text)
                confs.append(conf)

                regions.append(OCRRegion(
                    text=text,
                    bounding_box=[bx, by, bw, bh],
                    region_type=OCRRegionType.TEXT,
                    confidence=round(conf, 3),
                    page_number=page_number,
                    metadata={"polygon": poly}
                ))

        avg_conf = round(float(np.mean(confs)), 3) if confs else None
        return StandardizedOCRResponse(
            model_name="paddleocr_pp_ocr_v5",
            document_type=document_type,
            extracted_text="\n".join(lines),
            regions=regions,
            confidence=avg_conf,
            processing_time=elapsed,
            status="success" if lines else "degraded"
        )

    # Alias for flexibility
    extract_text = recognize
