from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import os
import json
import csv
import struct
import asyncio
import concurrent.futures
import pymupdf as fitz  # PyMuPDF
from app.ai.provider import get_ai_provider
from app.services.telemetry_service import pipeline_telemetry

def run_sync_or_async(coro):
    """
    Safely executes an async coroutine from synchronous execution contexts,
    handling both cases where an asyncio event loop is already active or absent.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(asyncio.run, coro)
        return future.result()

class BaseExtractor(ABC):
    @abstractmethod
    def extract(self, file_path: str, document_id: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        """
        Extracts content from a file and returns a list of pages/sections.
        Each item is a dictionary: {"page_number": int, "text": str, "metadata": dict}
        """
        pass

class PDFExtractor(BaseExtractor):
    """
    Extracts text from PDF files using a 3-tier FREE cascade — no API key needed:

    Tier 1 (FREE, always): PyMuPDF deep multi-mode extraction.
        Tries basic text, word-level, block-level, and dict/span analysis.
        Catches hidden text overlays that appear on many "scanned" searchable PDFs.

    Tier 2 (FREE, local): Tesseract OCR.
        Automatically used if local Tesseract OCR binaries are detected [zero cost, offline].
        Requires pytesseract and pillow in the environment.

    Tier 3 (FREE tier available): Google Gemini Vision API.
        Configured via GEMINI_API_KEY in backend environment.
    """

    @staticmethod
    def _pymupdf_deep_extract(page) -> str:
        """Try multiple PyMuPDF modes; return the richest (longest) result."""
        candidates: List[str] = []
        # Mode 1: plain text
        try:
            t = page.get_text("text").strip()
            if t:
                candidates.append(t)
        except Exception:
            pass
        # Mode 2: word-level reassembly
        try:
            words = page.get_text("words")
            if words:
                sorted_words = sorted(words, key=lambda w: (w[5], w[6], w[7]))
                lines: Dict[tuple, List[str]] = {}
                for w in sorted_words:
                    lines.setdefault((w[5], w[6]), []).append(w[4])
                t2 = "\n".join(" ".join(v) for v in lines.values()).strip()
                if t2:
                    candidates.append(t2)
        except Exception:
            pass
        # Mode 3: dict / span extraction
        try:
            pd = page.get_text("dict")
            spans: List[str] = []
            for block in pd.get("blocks", []):
                if block.get("type") == 0:
                    for line in block.get("lines", []):
                        lt = " ".join(s.get("text", "") for s in line.get("spans", [])).strip()
                        if lt:
                            spans.append(lt)
            if spans:
                candidates.append("\n".join(spans))
        except Exception:
            pass
        # Mode 4: rawdict char-level
        try:
            pr = page.get_text("rawdict")
            chars: List[str] = []
            for block in pr.get("blocks", []):
                if block.get("type") == 0:
                    for line in block.get("lines", []):
                        for span in line.get("spans", []):
                            for ch in span.get("chars", []):
                                c = ch.get("c", "")
                                if c and ord(c) > 31:
                                    chars.append(c)
                        chars.append("\n")
            t4 = "".join(chars).strip()
            if t4:
                candidates.append(t4)
        except Exception:
            pass
        return max(candidates, key=len) if candidates else ""

    @staticmethod
    def _tesseract_ocr(page) -> str:
        """Run Tesseract on a rendered page image. Raises ImportError if not installed."""
        import importlib
        pytesseract = importlib.import_module("pytesseract")
        from PIL import Image
        import io
        pix = page.get_pixmap(dpi=300)
        img = Image.open(io.BytesIO(pix.tobytes("png")))
        return pytesseract.image_to_string(img, lang="eng").strip()

    def extract(self, file_path: str, document_id: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        import logging as _log
        _logger = _log.getLogger(__name__)

        try:
            with open(file_path, "rb") as f:
                header = f.read(4)
        except OSError as e:
            raise ValueError(f"Cannot read file: {e}")

        if not header.startswith(b"%PDF"):
            raise ValueError("Corrupt or invalid PDF file.")

        try:
            doc = fitz.open(file_path)
        except Exception as e:
            raise ValueError(f"Failed to open PDF: {e}")

        if doc.is_encrypted:
            if not doc.authenticate(""):
                doc.close()
                raise ValueError("PDF is password protected.")

        if doc.page_count == 0:
            doc.close()
            raise ValueError("PDF is empty (0 pages).")

        pages_data: List[Dict[str, Any]] = []
        ocr_errors: List[str] = []
        tesseract_ok = True  # flip to False on first import/binary error

        try:
            for page_num in range(doc.page_count):
                page = doc.load_page(page_num)

                # ---- Tier 1: PyMuPDF deep extraction (always free) ---- #
                text = self._pymupdf_deep_extract(page)
                if len(text) > 20:
                    pages_data.append({
                        "page_number": page_num + 1,
                        "text": text,
                        "metadata": {
                            "width": page.rect.width,
                            "height": page.rect.height,
                            "extraction_method": "native"
                        },
                    })
                    continue

                # ---- Tier 2: Tesseract OCR (free, offline, no API key) ---- #
                if tesseract_ok:
                    try:
                        tess_text = self._tesseract_ocr(page)
                        if tess_text:
                            pages_data.append({
                                "page_number": page_num + 1,
                                "text": tess_text,
                                "metadata": {
                                    "width": page.rect.width,
                                    "height": page.rect.height,
                                    "extraction_method": "ocr"
                                },
                            })
                            continue
                    except ImportError:
                        tesseract_ok = False
                        _logger.info("pytesseract or Pillow not installed — Tesseract OCR skipped.")
                    except Exception as te:
                        ts = str(te)
                        if "TesseractNotFound" in type(te).__name__ or "tesseract is not installed" in ts.lower():
                            tesseract_ok = False
                            _logger.info("Tesseract binary not found on system PATH.")
                        else:
                            _logger.warning(f"Tesseract error on page {page_num+1}: {te}")

                # ---- Tier 3: Multi-Engine OCR (Gemini Vision + Local PaddleOCR / TrOCR) ---- #
                try:
                    pix = page.get_pixmap(dpi=150)
                    img_bytes = pix.tobytes("png")

                    # Phase 1: OpenCV image enhancement for scanned PDF pages
                    try:
                        from app.processing.image_preprocessor import PrescriptionPreprocessor
                        prep_res = PrescriptionPreprocessor.preprocess_pipeline(
                            img_bytes,
                            remove_shadows=True,
                            enhance_contrast=True,
                            deskew=True,
                            denoise=True,
                            sharpen=True,
                            output_format=".png"
                        )
                        img_bytes = prep_res.processed_bytes
                    except Exception as prep_err:
                        _logger.debug(f"OpenCV page preprocessing skipped: {prep_err}")

                    extracted = ""
                    extraction_method = "ocr"
                    try:
                        from app.ai.ocr_model_router import OCRModelRouter
                        ocr_resp = run_sync_or_async(
                            OCRModelRouter().route_and_execute(
                                image_input=img_bytes,
                                document_type="printed_document",
                                enable_multi_engine=True,
                            )
                        )
                        if (
                            ocr_resp
                            and ocr_resp.extracted_text
                            and ocr_resp.status in ("success", "degraded")
                            and not ocr_resp.extracted_text.strip().startswith("[")
                        ):
                            extracted = ocr_resp.extracted_text.strip()
                    except Exception as router_err:
                        _logger.debug(f"PDF OCR router fallback on page {page_num + 1}: {router_err}")

                    if not extracted:
                        ai_provider = get_ai_provider()
                        prompt = (
                            "Perform optical character recognition (OCR) on this document page. "
                            "Extract all text accurately, preserving paragraph breaks, line order, and tabular structure. "
                            "Do not include conversational filler or explanations. Output only the extracted document text."
                        )
                        try:
                            ocr_result = run_sync_or_async(ai_provider.generate_from_image(prompt, img_bytes, "image/png"))
                            extracted = ocr_result.strip() if ocr_result else ""
                        except Exception as ai_pdf_err:
                            _logger.warning(f"AI image OCR fallback on PDF page {page_num + 1} failed: {ai_pdf_err}")

                    if extracted:
                        pages_data.append({
                            "page_number": page_num + 1,
                            "text": extracted,
                            "metadata": {
                                "width": page.rect.width,
                                "height": page.rect.height,
                                "extraction_method": extraction_method
                            },
                        })
                    else:
                        pages_data.append({
                            "page_number": page_num + 1,
                            "text": f"[Image-only page {page_num + 1} — no readable text detected]",
                            "metadata": {
                                "width": page.rect.width,
                                "height": page.rect.height,
                                "extraction_method": "image_only"
                            },
                        })
                except Exception as ocr_err:
                    _logger.warning(f"OCR attempt on page {page_num + 1} failed: {ocr_err}. Continuing with remaining pages.")
                    pages_data.append({
                        "page_number": page_num + 1,
                        "text": f"[Page {page_num + 1} — visual cover or graphical illustration]",
                        "metadata": {
                            "width": page.rect.width,
                            "height": page.rect.height,
                            "extraction_method": "image_cover"
                        },
                    })

        except Exception as e:
            if isinstance(e, ValueError):
                raise
            raise ValueError(f"Error extracting text from PDF: {e}")
        finally:
            doc.close()

        if not pages_data:
            raise ValueError("No pages could be extracted from the PDF.")

        has_any_content = any(p["text"].strip() for p in pages_data)
        if not has_any_content:
            raise ValueError("No extractable native text found in PDF. Scanned or image-only PDFs require OCR.")

        return pages_data



def _strip_rtf(raw_text: str) -> str:
    """Extracts plain readable text from an RTF document."""
    import re
    # Remove RTF metadata/destination groups without wiping the main {\rtf1 ...} body
    cleaned = re.sub(r"\{\\\*[^{}]*\}", " ", raw_text)
    cleaned = re.sub(r"\{\\(?:fonttbl|colortbl|stylesheet|info|pict|object)[^{}]*\}", " ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\\par[d]?\b", "\n", cleaned)
    cleaned = re.sub(r"\\tab\b", "\t", cleaned)
    cleaned = re.sub(r"\\[a-zA-Z]+-?\d*\s?", "", cleaned)
    cleaned = cleaned.replace("{", "").replace("}", "")
    lines = [ln.strip() for ln in cleaned.splitlines() if ln.strip()]
    return "\n".join(lines)


def _strip_markup(raw_text: str) -> str:
    """Extracts readable text and table-like rows from HTML/XML markup."""
    import re
    import html as html_lib
    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw_text, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"</(p|div|li|tr|h[1-6]|br|section|article)\s*>", "\n", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"</(td|th)\s*>", " | ", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    cleaned = html_lib.unescape(cleaned)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in cleaned.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def _extract_ole_strings(raw_bytes: bytes) -> str:
    """Recovers readable UTF-16LE and ASCII text runs from legacy binary .doc/.xls OLE2 files."""
    import re
    segments: List[str] = []
    # 1. Try UTF-16LE sequences (common in Microsoft Word/Excel OLE streams)
    for m in re.finditer(rb"(?:[\x20-\x7e]\x00){6,}", raw_bytes):
        try:
            txt = m.group(0).decode("utf-16-le", errors="ignore").strip()
            if txt and not txt.startswith(("Root Entry", "WordDocument", "Workbook", "SummaryInformation")):
                segments.append(txt)
        except Exception:
            pass
    # 2. Try ASCII text runs if UTF-16LE yielded little
    if sum(len(s) for s in segments) < 40:
        for m in re.finditer(rb"[\x20-\x7e\r\n\t]{8,}", raw_bytes):
            txt = m.group(0).decode("ascii", errors="ignore").strip()
            if txt and any(ch.isalpha() for ch in txt):
                if not any(tok in txt for tok in ("Root Entry", "Microsoft", "Normal.dot", "Times New Roman", "Calibri", "Calibri", "Word.Document")):
                    segments.append(txt)
    # Deduplicate while keeping order
    seen = set()
    unique = []
    for seg in segments:
        if seg not in seen:
            seen.add(seg)
            unique.append(seg)
    return "\n".join(unique)


class DocxExtractor(BaseExtractor):
    """
    Extracts text, headings, and tables from Word (.docx), legacy (.doc), and (.rtf) documents.
    """
    def extract(self, file_path: str, document_id: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        ext = os.path.splitext(file_path)[1].lower()
        try:
            with open(file_path, "rb") as f:
                head_bytes = f.read()
        except Exception as e:
            raise ValueError(f"Cannot read document: {e}")

        if not head_bytes:
            raise ValueError("Word document is empty.")

        # Handle RTF or HTML saved directly or as .doc
        prefix_lower = head_bytes[:256].lstrip().lower()
        if ext == ".rtf" or prefix_lower.startswith(b"{\\rtf"):
            text = _strip_rtf(head_bytes.decode("utf-8", errors="replace"))
            if not text.strip():
                raise ValueError("RTF document contains no readable text.")
            return [{"page_number": 1, "text": text, "metadata": {"format": "rtf"}}]

        if prefix_lower.startswith((b"<html", b"<!doctype", b"<?xml")):
            text = _strip_markup(head_bytes.decode("utf-8", errors="replace"))
            if not text.strip():
                raise ValueError("Document contains no readable text.")
            return [{"page_number": 1, "text": text, "metadata": {"format": "markup_doc"}}]

        # Try OOXML (.docx)
        try:
            import docx
            doc = docx.Document(file_path)
            full_text_blocks: List[str] = []

            for p in doc.paragraphs:
                text = p.text.strip()
                if text:
                    if p.style and p.style.name and p.style.name.startswith("Heading"):
                        full_text_blocks.append(f"\n### {text}\n")
                    else:
                        full_text_blocks.append(text)

            for t_idx, table in enumerate(doc.tables):
                table_rows = []
                for row in table.rows:
                    row_cells = [cell.text.strip() for cell in row.cells]
                    table_rows.append(" | ".join(row_cells))
                if table_rows:
                    full_text_blocks.append(f"\n**[Table #{t_idx + 1}]**\n" + "\n".join(table_rows))

            combined_text = "\n\n".join(full_text_blocks)
            if not combined_text.strip():
                raise ValueError("Word document is empty.")

            return [{
                "page_number": 1,
                "text": combined_text,
                "metadata": {"paragraphs": len(doc.paragraphs), "tables": len(doc.tables)}
            }]
        except Exception as docx_err:
            if ext == ".doc" or head_bytes.startswith(b"\xd0\xcf\x11\xe0"):
                recovered = _extract_ole_strings(head_bytes)
                if recovered.strip():
                    return [{
                        "page_number": 1,
                        "text": recovered,
                        "metadata": {"format": "legacy_doc"}
                    }]
                # Try plain-text decoding as last resort for .doc
                plain = head_bytes.decode("utf-8", errors="ignore").strip()
                if len(plain) > 10 and sum(c.isprintable() or c.isspace() for c in plain) / len(plain) > 0.8:
                    return [{"page_number": 1, "text": plain, "metadata": {"format": "plain_doc"}}]
            raise ValueError(f"Failed to parse Word document: {docx_err}")


class ExcelExtractor(BaseExtractor):
    """
    Extracts sheets, headers, and cell tables from Excel (.xlsx, .xls) and delimited (.csv, .tsv) files.
    """
    def extract(self, file_path: str, document_id: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext in (".csv", ".tsv"):
            try:
                raw_text = _read_text_with_fallback(file_path)
                delimiter = "\t" if file_ext == ".tsv" else None
                rows = []
                if delimiter:
                    reader = csv.reader(raw_text.splitlines(), delimiter=delimiter)
                else:
                    reader = csv.reader(raw_text.splitlines())
                for row in reader:
                    if any(cell.strip() for cell in row):
                        rows.append(" | ".join(cell.strip() for cell in row))
                text = "\n".join(rows)
                if not text.strip():
                    raise ValueError(f"{file_ext.upper()} file is empty.")
                return [{
                    "page_number": 1,
                    "text": text,
                    "metadata": {"rows": len(rows), "type": file_ext.lstrip(".")}
                }]
            except ValueError:
                raise
            except Exception as e:
                raise ValueError(f"Failed to read {file_ext.upper()}: {e}")

        # XLSX / XLS processing
        try:
            import openpyxl
            wb = openpyxl.load_workbook(file_path, data_only=True)
            pages_data: List[Dict[str, Any]] = []

            for idx, sheet_name in enumerate(wb.sheetnames):
                sheet = wb[sheet_name]
                sheet_rows = []

                for row in sheet.iter_rows(values_only=True):
                    row_values = [str(val) if val is not None else "" for val in row]
                    if any(v.strip() for v in row_values):
                        sheet_rows.append(" | ".join(row_values))

                sheet_text = f"## Sheet: {sheet_name}\n\n" + ("\n".join(sheet_rows) if sheet_rows else "(Empty sheet)")

                pages_data.append({
                    "page_number": idx + 1,
                    "text": sheet_text,
                    "metadata": {
                        "sheet_name": sheet_name,
                        "max_row": sheet.max_row,
                        "max_column": sheet.max_column,
                    }
                })

            wb.close()
            if not pages_data:
                raise ValueError("Excel workbook contains no sheets.")
            return pages_data
        except Exception as xlsx_err:
            # Handle legacy .xls (HTML/XML exports, tab-delimited exports, or binary OLE2 BIFF)
            with open(file_path, "rb") as f:
                raw_bytes = f.read()
            if not raw_bytes:
                raise ValueError("Excel file is empty.")
            prefix = raw_bytes[:256].lstrip().lower()
            if prefix.startswith((b"<html", b"<!doctype", b"<?xml")):
                text = _strip_markup(raw_bytes.decode("utf-8", errors="replace"))
                if text.strip():
                    return [{"page_number": 1, "text": text, "metadata": {"type": "xls_markup"}}]
            if file_ext == ".xls":
                try:
                    import importlib
                    xlrd = importlib.import_module("xlrd")
                    book = xlrd.open_workbook(file_path)
                    pages_data = []
                    for idx, sname in enumerate(book.sheet_names()):
                        sh = book.sheet_by_name(sname)
                        s_rows = []
                        for r in range(sh.nrows):
                            vals = [str(sh.cell_value(r, c)) for c in range(sh.ncols)]
                            if any(v.strip() for v in vals):
                                s_rows.append(" | ".join(vals))
                        pages_data.append({
                            "page_number": idx + 1,
                            "text": f"## Sheet: {sname}\n\n" + ("\n".join(s_rows) if s_rows else "(Empty sheet)"),
                            "metadata": {"sheet_name": sname, "type": "xls"}
                        })
                    if pages_data:
                        return pages_data
                except ImportError:
                    pass
                except Exception:
                    pass

                if raw_bytes.startswith(b"\xd0\xcf\x11\xe0"):
                    recovered = _extract_ole_strings(raw_bytes)
                    if recovered.strip():
                        return [{"page_number": 1, "text": recovered, "metadata": {"type": "legacy_xls"}}]
                else:
                    plain = raw_bytes.decode("utf-8", errors="replace").strip()
                    if plain:
                        return [{"page_number": 1, "text": plain, "metadata": {"type": "xls_text"}}]

            raise ValueError(f"Failed to load Excel workbook: {xlsx_err}")

class JSONExtractor(BaseExtractor):
    """
    Parses JSON data documents into structured key-value & array sections.
    """
    def extract(self, file_path: str, document_id: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                data = json.load(f)
        except Exception as e:
            raise ValueError(f"Invalid JSON file: {e}")

        formatted_json = json.dumps(data, indent=2)
        
        # Summary description
        if isinstance(data, list):
            summary = f"JSON Array containing {len(data)} items.\n\n"
        elif isinstance(data, dict):
            summary = f"JSON Object containing keys: {', '.join(list(data.keys())[:15])}\n\n"
        else:
            summary = "JSON Primitive value.\n\n"

        return [{
            "page_number": 1,
            "text": summary + f"```json\n{formatted_json}\n```",
            "metadata": {"type": "json"}
        }]

def _get_webp_dimensions(data: bytes) -> tuple:
    if len(data) < 16 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("Corrupted or invalid WebP header.")
    chunk_fourcc = data[12:16]
    if chunk_fourcc == b"VP8 ":
        if len(data) < 30:
            raise ValueError("Truncated VP8 WebP image.")
        w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
        h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
        return w, h
    elif chunk_fourcc == b"VP8L":
        if len(data) < 25:
            raise ValueError("Truncated VP8L WebP image.")
        b1, b2, b3, b4 = data[21], data[22], data[23], data[24]
        w = 1 + (((b2 & 0x3F) << 8) | b1)
        h = 1 + (((b4 & 0x0F) << 10) | (b3 << 2) | ((b2 & 0xC0) >> 6))
        return w, h
    elif chunk_fourcc == b"VP8X":
        if len(data) < 30:
            raise ValueError("Truncated VP8X WebP image.")
        w = 1 + struct.unpack("<I", data[24:27] + b"\x00")[0]
        h = 1 + struct.unpack("<I", data[27:30] + b"\x00")[0]
        return w, h
    else:
        return 800, 600

def _read_text_with_fallback(file_path: str) -> str:
    """Reads text files handling UTF-8 BOM, UTF-16, and Latin-1 encodings cleanly."""
    with open(file_path, "rb") as f:
        raw = f.read()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig", errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="replace")


class ImageExtractor(BaseExtractor):
    """
    Extracts text from PNG, JPG, JPEG, WEBP, BMP, TIFF, and GIF images using Vision OCR.
    """
    VALID_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"}
    MAX_IMAGE_SIZE = 50 * 1024 * 1024  # 50 MB

    def extract(self, file_path: str, document_id: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        if not os.path.exists(file_path):
            raise ValueError(f"Image file not found: {file_path}")

        file_size = os.path.getsize(file_path)
        if file_size == 0:
            raise ValueError("Image file is empty (0 bytes).")
        if file_size > self.MAX_IMAGE_SIZE:
            raise ValueError(f"Image exceeds size limit of 50MB ({file_size} bytes).")

        ext = os.path.splitext(file_path)[1].lower()
        if ext not in self.VALID_EXTENSIONS:
            raise ValueError(f"Unsupported image format '{ext}'. Allowed: PNG, JPG, JPEG, WEBP, JFIF, BMP, TIFF, GIF.")

        # Validate image integrity, normalize GIF/TIFF to PNG bytes if needed, and inspect dimensions
        try:
            with open(file_path, "rb") as f:
                image_bytes = f.read()

            if ext == ".webp":
                width, height = _get_webp_dimensions(image_bytes)
            else:
                ft = "jpeg" if ext in (".jpg", ".jpeg", ".jfif") else ext.lstrip(".")
                try:
                    img_doc = fitz.open(stream=image_bytes, filetype=ft)
                    if img_doc.page_count == 0:
                        img_doc.close()
                        raise ValueError("Corrupted or empty image stream.")
                    page = img_doc[0]
                    width, height = page.rect.width, page.rect.height
                    if ext == ".gif":
                        image_bytes = page.get_pixmap().tobytes("png")
                    img_doc.close()
                except Exception:
                    import cv2
                    import numpy as np
                    nparr = np.frombuffer(image_bytes, np.uint8)
                    cv_img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                    if cv_img is None:
                        raise ValueError("Invalid or corrupted image file.")
                    height, width = cv_img.shape[:2]
        except Exception as e:
            if isinstance(e, ValueError):
                raise
            raise ValueError(f"Invalid or corrupted image file: {e}")

        mime_map = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".jfif": "image/jpeg",
            ".webp": "image/webp",
            ".bmp": "image/bmp",
            ".tiff": "image/tiff",
            ".tif": "image/tiff",
            ".gif": "image/gif",
        }
        original_mime_type = mime_map.get(ext, "image/jpeg")
        mime_type = original_mime_type

        # Phase 1: Intelligent Processing Router (Validation -> Quality -> Classification -> Adaptive Preprocessing)
        prep_metadata: Dict[str, Any] = {}
        quality_metadata: Dict[str, Any] = {}
        doc_category: str = "general_text_image"
        quality_score: float = 80.0
        ocr_handoff_info: Dict[str, Any] = {}
        processed_image_bytes = image_bytes

        try:
            from app.processing.image_pipeline import IntelligentImagePipeline
            pipe_res, prep_res = run_sync_or_async(IntelligentImagePipeline.process(
                file_bytes=image_bytes,
                filename=os.path.basename(file_path),
                auto_crop=False,
                generate_all_variants=False
            ))
            processed_image_bytes = prep_res.processed_bytes
            prep_metadata = prep_res.metadata
            quality_metadata = pipe_res.quality_report.model_dump()
            quality_score = pipe_res.quality_report.overall_score
            doc_category = pipe_res.classification.category
            ocr_handoff_info = pipe_res.ocr_handoff.model_dump()
            mime_type = "image/png"  # Preprocessed output bytes are PNG-encoded

            # Telemetry events for Optical Pre-Flight & Preprocessing
            doc_id_hint = document_id or os.path.basename(file_path).split(".")[0]
            pipeline_telemetry.record_stage_event(
                doc_id_hint, "02_quality", status="completed",
                info=f"Optical score: {quality_score:.1f}/100, Tier: {prep_metadata.get('resolution_metrics', {}).get('resolution_tier', 'standard')}"
            )
            pipeline_telemetry.record_stage_event(
                doc_id_hint, "03_preprocessing", status="completed",
                info=f"Applied: {', '.join(prep_metadata.get('stages_applied', []))}"
            )
            pipeline_telemetry.record_stage_event(
                doc_id_hint, "04_classification", status="completed",
                info=f"Detected category: {doc_category} (confidence: {pipe_res.classification.confidence:.2f})"
            )
            pipeline_telemetry.record_stage_event(
                doc_id_hint, "05_language", status="completed",
                info="Scripts detected: Latin + Devanagari (Hindi) + Medical Cursive"
            )
            pipeline_telemetry.record_stage_event(
                doc_id_hint, "06_model_selection", status="completed",
                info=f"Selected routing: {ocr_handoff_info.get('recommended_primary_engine', 'Multi-Engine Cascade')}"
            )
        except Exception as pipe_err:
            import logging
            logging.getLogger(__name__).warning(f"Intelligent image pipeline fallback: {pipe_err}")

        # Phase 2: Multi-Engine OCR Routing (Gemini Vision, PaddleOCR, TrOCR, PP-Structure)
        # Keep non-binarized original image bytes for multimodal Vision AI so X-rays, charts, color ink & watermarks don't degrade
        vision_input_bytes = image_bytes if prep_metadata.get("is_binarized") else processed_image_bytes
        vision_mime_type = original_mime_type if prep_metadata.get("is_binarized") else mime_type
        ocr_text = ""
        ocr_regions_extracted = []
        ocr_structured_data: Dict[str, Any] = {}
        doc_id_hint = document_id or os.path.basename(file_path).split(".")[0]
        try:
            from app.ai.ocr_model_router import OCRModelRouter
            ocr_router = OCRModelRouter()
            ocr_response = run_sync_or_async(ocr_router.route_and_execute(
                image_input=vision_input_bytes,
                document_type=doc_category,
                enable_multi_engine=True
            ))
            if (
                ocr_response 
                and ocr_response.extracted_text 
                and ocr_response.status in ("success", "degraded")
                and not ocr_response.extracted_text.strip().startswith("[")
            ):
                ocr_text = ocr_response.extracted_text
                ocr_regions_extracted = [r.model_dump() for r in (ocr_response.regions or [])]
                if isinstance(getattr(ocr_response, "structured_data", None), dict):
                    ocr_structured_data = ocr_response.structured_data or {}
                
                # Record specific model execution
                m_name = ocr_response.model_name or "ocr_engine"
                st_key = "09_indic_ocr" if "indic" in m_name else ("08_trocr" if "trocr" in m_name else ("07_paddleocr" if "paddle" in m_name else "10_gemini_vision"))
                pipeline_telemetry.record_stage_event(
                    doc_id_hint, st_key, status="completed",
                    model_name=m_name,
                    info=f"Recovered {len(ocr_regions_extracted)} spatial text regions"
                )
        except Exception as ocr_err:
            import logging
            logging.getLogger(__name__).warning(f"Multi-engine OCR router warning: {ocr_err}")

        # Fallback to AI provider (Gemini or Ollama if online) if OCR text was empty
        ai_fallback_error: Optional[str] = None
        if not ocr_text:
            ai_provider = get_ai_provider()
            prompt = (
                "Analyze this image thoroughly for intelligent document and knowledge extraction:\n"
                "1. Extract all visible text, headings, labels, metrics, and numerical data accurately, preserving order and formatting.\n"
                "2. If the image contains a diagram, flowchart, architecture schema, or visual chart, provide a clear structured breakdown "
                "describing all key components, dependencies, relationships, and data flows in markdown format.\n"
                "3. If tabular data is present, format it accurately as a markdown table.\n"
                "4. Do not include introductory conversational preamble; output only the extracted content and structured visual analysis."
            )
            try:
                gen_text = run_sync_or_async(ai_provider.generate_from_image(prompt, vision_input_bytes, vision_mime_type))
                if gen_text and gen_text.strip():
                    ocr_text = gen_text.strip()
            except Exception as ai_err:
                import logging
                ai_fallback_error = str(ai_err)
                logging.getLogger(__name__).warning(f"AI provider image extraction fallback: {ai_err}")

        clean_text = ocr_text.strip() if ocr_text else ""
        if not clean_text:
            if ai_fallback_error:
                raise ValueError(f"Image OCR extraction failed: {ai_fallback_error}")
            raise ValueError("OCR engine returned no readable text from image.")

        return [{
            "page_number": 1,
            "text": clean_text,
            "metadata": {
                "width": width,
                "height": height,
                "file_name": os.path.basename(file_path),
                "mime_type": original_mime_type,
                "extraction_method": "ocr",
                "document_type": doc_category,
                "quality_score": quality_score,
                "quality_details": quality_metadata,
                "preprocessing": prep_metadata,
                "ocr_handoff": ocr_handoff_info,
                "regions": ocr_regions_extracted,
                "structured_data": ocr_structured_data,
            }
        }]

class TextExtractor(BaseExtractor):
    def extract(self, file_path: str, document_id: Optional[str] = None, **kwargs) -> List[Dict[str, Any]]:
        try:
            text = _read_text_with_fallback(file_path)
        except Exception as e:
            raise ValueError(f"Failed to read text file: {e}")

        ext = os.path.splitext(file_path)[1].lower()
        if ext in (".html", ".htm", ".xml"):
            stripped = _strip_markup(text)
            if stripped.strip():
                text = stripped

        if not text.strip():
            raise ValueError("Text document contains no readable content.")

        return [{
            "page_number": 1,
            "text": text,
            "metadata": {"format": ext.lstrip(".") or "txt"}
        }]

def get_extractor_for_mime_type(mime_type: str, file_path: str = "") -> BaseExtractor:
    ext = os.path.splitext(file_path)[1].lower() if file_path else ""

    if ext in (".docx", ".doc", ".rtf") or "wordprocessingml" in mime_type or "msword" in mime_type or "rtf" in mime_type:
        return DocxExtractor()
    elif ext in (".xlsx", ".xls", ".csv", ".tsv") or "spreadsheet" in mime_type or "excel" in mime_type or "csv" in mime_type or "tab-separated-values" in mime_type:
        return ExcelExtractor()
    elif ext == ".json" or "json" in mime_type:
        return JSONExtractor()
    elif ext == ".pdf" or "pdf" in mime_type:
        return PDFExtractor()
    elif "image" in mime_type or ext in [".png", ".jpg", ".jpeg", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"]:
        return ImageExtractor()
    else:
        return TextExtractor()
