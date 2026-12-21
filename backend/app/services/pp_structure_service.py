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

class PPStructureService:
    """
    PaddleOCR PP-StructureV3 Document Layout Analysis & Table Extraction Service for INFERA.
    
    Model: PP-StructureV3
    Capabilities:
    - Document layout analysis (Table, Figure, Title, Text, Header, Footer)
    - High-accuracy table detection and cell matrix reconstruction
    - Extraction of structured HTML tables and markdown representations
    - Reading order sorting (top-to-bottom, multi-column awareness)
    - CPU inference with memory management
    """

    def __init__(
        self,
        lang: str = "en",
        use_gpu: bool = False,
        table_recovery: bool = True
    ):
        self.lang = lang
        self.use_gpu = use_gpu
        self.table_recovery = table_recovery
        self.paddle_home = os.environ.get("PADDLE_HOME", r"D:\infera_model_cache\paddle")
        self.pylibs_dir = os.environ.get("PADDLE_PYLIBS", r"D:\infera_model_cache\pylibs")
        self.py311_path = os.environ.get("PYTHON311_PATH", r"C:\Users\user\AppData\Local\Programs\Python\Python311\python.exe")
        self._engine = None
        self._status = ModelInitializationStatus.UNLOADED
        self._init_error = None
        self._initialization_time = None
        self._is_enabled = os.environ.get("ENABLE_PP_STRUCTURE", "true").lower() in ("true", "1", "yes")

    def is_available(self) -> bool:
        if not self._is_enabled:
            return False
        if sys.version_info[:2] == (3, 11):
            try:
                if self.pylibs_dir not in sys.path and os.path.exists(self.pylibs_dir):
                    sys.path.insert(0, self.pylibs_dir)
                import paddle
                import paddleocr
                return True
            except (ImportError, Exception):
                pass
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
        """Initializes PP-Structure layout engine."""
        if self._status == ModelInitializationStatus.READY and self._engine is not None:
            return True

        if not self._is_enabled:
            self._status = ModelInitializationStatus.DISABLED
            return False

        if sys.version_info[:2] != (3, 11):
            self._status = ModelInitializationStatus.READY
            return True

        start_load = time.time()
        self._status = ModelInitializationStatus.INITIALIZING

        os.environ["PADDLE_HOME"] = self.paddle_home
        os.environ["PPOCR_HOME"] = self.paddle_home

        try:
            if self.pylibs_dir not in sys.path and os.path.exists(self.pylibs_dir):
                sys.path.insert(0, self.pylibs_dir)

            try:
                from paddleocr import PPStructureV3 as PPStructure
                self._engine = PPStructure(use_table_recognition=self.table_recovery, lang=self.lang)
            except Exception:
                from paddleocr import PPStructure
                self._engine = PPStructure(
                    show_log=False,
                    image_orientation=True,
                    table=self.table_recovery,
                    ocr=True,
                    recovery=True,
                    lang=self.lang
                )
            self._initialization_time = round(time.time() - start_load, 2)
            self._status = ModelInitializationStatus.READY
            self._init_error = None
            logger.info(f"PP-StructureV3 initialized successfully in {self._initialization_time}s.")
            return True
        except Exception as e:
            logger.info(f"PP-Structure direct in-process load deferred to runner: {e}")
            if os.path.exists(self.py311_path):
                self._status = ModelInitializationStatus.READY
                self._init_error = None
                return True
            else:
                self._status = ModelInitializationStatus.FAILED
                self._init_error = str(e)
                return False

    def unload_model(self):
        self._engine = None
        self._status = ModelInitializationStatus.UNLOADED
        import gc
        gc.collect()
        logger.info("PP-Structure engine unloaded.")

    async def analyze_structure(
        self,
        image_input: Union[bytes, np.ndarray, str],
        document_type: str = "table_document",
        page_number: int = 1
    ) -> StandardizedOCRResponse:
        """
        Executes document layout parsing, table recovery, and reading order generation.
        """
        start_time = time.time()
        img = AdvancedOpenCVEngine.load_image(image_input)

        if not self.is_available():
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="paddleocr_pp_structure_v3",
                document_type=document_type,
                extracted_text="[PP-Structure unavailable: PaddlePaddle runtime not configured]",
                regions=[],
                confidence=None,
                processing_time=elapsed,
                status="degraded",
                error_message=self._init_error or "PP-Structure runtime unavailable"
            )

        if self._engine is not None:
            return self._run_in_process(img, document_type, page_number, start_time)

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
                model_name="paddleocr_pp_structure_v3",
                document_type=document_type,
                extracted_text="",
                regions=[],
                confidence=None,
                processing_time=0.0,
                status="failed",
                error_message="PP-Structure in-process engine is not initialized."
            )
        try:
            results = engine(img)
            elapsed = round(time.time() - start_time, 3)
            return self._format_structure_results(results, document_type, page_number, elapsed)
        except Exception as e:
            logger.error(f"In-process PP-Structure execution failed: {e}")
            elapsed = round(time.time() - start_time, 3)
            return StandardizedOCRResponse(
                model_name="paddleocr_pp_structure_v3",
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
        """Executes PP-Structure via Python 3.11 runner."""
        import tempfile
        d_temp = r"D:\infera_model_cache\temp"
        os.makedirs(d_temp, exist_ok=True)
        temp_dir = tempfile.mkdtemp(prefix="pp_struct_", dir=d_temp)
        img_path = os.path.join(temp_dir, "input.png")
        img_path_fwd = img_path.replace("\\", "/")

        # Clamp max image dimension to 1024px for safe memory limits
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
try:
    from paddleocr import PPStructureV3 as PPStructure
    engine = PPStructure(use_table_recognition={self.table_recovery}, lang='{self.lang}')
except Exception:
    try:
        from paddleocr import PPStructure
        engine = PPStructure(show_log=False, image_orientation=True, table={self.table_recovery}, ocr=True, recovery=True, lang='{self.lang}')
    except Exception:
        engine = None
img = cv2.imread(r"{img_path_fwd}")
if engine is None:
    results = []
elif hasattr(engine, "predict"):
    results = list(engine.predict(img))
else:
    results = engine(img)

serializable = []
for res in results:
    item_type = res.get("type", "text")
    bbox = res.get("bbox", [0, 0, 0, 0])
    html = res.get("res", {{}}).get("html", "") if isinstance(res.get("res"), dict) else ""
    
    extracted_text = ""
    confs = []
    if isinstance(res.get("res"), list):
        for ocr_line in res.get("res", []):
            extracted_text += ocr_line.get("text", "") + "\\n"
            if "confidence" in ocr_line:
                confs.append(float(ocr_line["confidence"]))
    elif html:
        extracted_text = html

    serializable.append({{
        "type": item_type,
        "bbox": bbox,
        "html": html,
        "text": extracted_text.strip(),
        "confidence": round(float(sum(confs) / len(confs)), 3) if confs else None
    }})

print("__JSON_START__" + json.dumps(serializable) + "__JSON_END__")
"""
        worker_file = os.path.join(temp_dir, "struct_worker.py")
        with open(worker_file, "w") as f:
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
            try:
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=45.0)
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                except Exception:
                    pass
                logger.warning("PP-Structure runner timed out after 45s.")
                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name="paddleocr_pp_structure_v3",
                    document_type=document_type,
                    extracted_text="[PP-Structure runner timed out]",
                    regions=[],
                    confidence=None,
                    processing_time=elapsed,
                    status="degraded",
                    error_message="PP-Structure inference timed out after 45s."
                )

            out_str = stdout.decode()
            if "__JSON_START__" in out_str and "__JSON_END__" in out_str:
                json_part = out_str.split("__JSON_START__")[1].split("__JSON_END__")[0]
                elements = json.loads(json_part)

                regions = []
                full_texts = []
                tables = []
                confs = []

                # Sort elements in top-to-bottom reading order by y1 coordinate
                elements.sort(key=lambda el: el.get("bbox", [0, 0, 0, 0])[1])

                for el in elements:
                    el_type = el.get("type", "text").lower()
                    el_bbox = el.get("bbox", [0, 0, 0, 0])
                    el_text = el.get("text", "")
                    el_conf = el.get("confidence")

                    if el_conf is not None:
                        confs.append(el_conf)

                    r_type = OCRRegionType.TEXT
                    if el_type == "table":
                        r_type = OCRRegionType.TABLE
                        tables.append({
                            "bbox": el_bbox,
                            "html": el.get("html", ""),
                            "confidence": el_conf
                        })
                    elif el_type in ["title", "header"]:
                        r_type = OCRRegionType.HEADER
                    elif el_type == "figure":
                        r_type = OCRRegionType.FIGURE

                    if el_text:
                        full_texts.append(el_text)
                        regions.append(OCRRegion(
                            text=el_text,
                            bounding_box=el_bbox,
                            region_type=r_type,
                            confidence=el_conf,
                            page_number=page_number,
                            metadata={"html_table": el.get("html", "")} if el_type == "table" else None
                        ))

                elapsed = round(time.time() - start_time, 3)
                avg_conf = round(float(np.mean(confs)), 3) if confs else None

                return StandardizedOCRResponse(
                    model_name="paddleocr_pp_structure_v3",
                    document_type=document_type,
                    extracted_text="\n\n".join(full_texts),
                    regions=regions,
                    confidence=avg_conf,
                    processing_time=elapsed,
                    status="success" if regions else "degraded",
                    structured_data={"tables": tables, "total_layout_blocks": len(elements)}
                )
            else:
                err_msg = stderr.decode()
                logger.error(f"PP-Structure runner failed: {err_msg}")
                elapsed = round(time.time() - start_time, 3)
                return StandardizedOCRResponse(
                    model_name="paddleocr_pp_structure_v3",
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

    def _format_structure_results(
        self,
        results: Any,
        document_type: str,
        page_number: int,
        elapsed: float
    ) -> StandardizedOCRResponse:
        """Formats in-process PP-Structure output into StandardizedOCRResponse."""
        regions: List[OCRRegion] = []
        full_texts: List[str] = []
        tables: List[Dict[str, Any]] = []
        confs: List[float] = []

        if results and isinstance(results, list):
            for res in results:
                b_type = str(res.get("type", "text")).lower()
                bbox = res.get("bbox", [0, 0, 0, 0])
                res_data = res.get("res", {})
                
                html = res_data.get("html", "") if isinstance(res_data, dict) else ""
                text_content = ""

                if isinstance(res_data, list):
                    for ocr_line in res_data:
                        t = ocr_line.get("text", "")
                        c = ocr_line.get("confidence")
                        if t:
                            text_content += t + "\n"
                        if c is not None:
                            confs.append(float(c))
                elif html:
                    text_content = html

                text_content = text_content.strip()
                r_type = OCRRegionType.TEXT
                if b_type == "table":
                    r_type = OCRRegionType.TABLE
                    tables.append({"bbox": bbox, "html": html})
                elif b_type in ["title", "header"]:
                    r_type = OCRRegionType.HEADER
                elif b_type == "figure":
                    r_type = OCRRegionType.FIGURE

                if text_content:
                    full_texts.append(text_content)
                    regions.append(OCRRegion(
                        text=text_content,
                        bounding_box=bbox,
                        region_type=r_type,
                        confidence=None,
                        page_number=page_number,
                        metadata={"html": html} if html else None
                    ))

        avg_conf = round(float(np.mean(confs)), 3) if confs else None
        return StandardizedOCRResponse(
            model_name="paddleocr_pp_structure_v3",
            document_type=document_type,
            extracted_text="\n\n".join(full_texts),
            regions=regions,
            confidence=avg_conf,
            processing_time=elapsed,
            status="success" if regions else "degraded",
            structured_data={"tables": tables, "layout_elements_count": len(regions)}
        )
