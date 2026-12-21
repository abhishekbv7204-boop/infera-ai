import os
import re
import csv
import io
import json
import uuid
import logging
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, field, asdict

import numpy as np
import cv2
import pymupdf as fitz

from app.services.pp_structure_service import PPStructureService
from app.processing.image_preprocessor import AdvancedOpenCVEngine

logger = logging.getLogger(__name__)


@dataclass
class TableCell:
    row_idx: int
    col_idx: int
    text: str
    is_header: bool = False
    row_span: int = 1
    col_span: int = 1
    bbox: Optional[Dict[str, float]] = None
    confidence: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "row_idx": self.row_idx,
            "col_idx": self.col_idx,
            "text": self.text,
            "is_header": self.is_header,
            "row_span": self.row_span,
            "col_span": self.col_span,
            "bbox": self.bbox,
            "confidence": self.confidence
        }


@dataclass
class ExtractedTable:
    table_id: str
    page_number: int
    headers: List[str] = field(default_factory=list)
    rows: List[List[str]] = field(default_factory=list)
    cells: List[TableCell] = field(default_factory=list)
    merged_cells: List[Dict[str, Any]] = field(default_factory=list)
    bbox: Optional[Dict[str, float]] = None
    caption: Optional[str] = None
    confidence: Optional[float] = None
    html_source: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_csv(self) -> str:
        """Exports table contents to a standard RFC 4180 CSV string."""
        output = io.StringIO()
        writer = csv.writer(output)
        if self.headers:
            writer.writerow(self.headers)
        for row in self.rows:
            writer.writerow(row)
        return output.getvalue()

    def to_json(self) -> List[Dict[str, Any]]:
        """
        Exports table to a structured JSON list of key-value records using headers.
        If no headers exist, uses col_0, col_1, etc.
        """
        col_names = self.headers if self.headers else [f"col_{i}" for i in range(len(self.rows[0]) if self.rows else 0)]
        records = []
        for row in self.rows:
            record = {}
            for idx, col in enumerate(col_names):
                val = row[idx] if idx < len(row) else ""
                record[col] = val
            records.append(record)
        return records

    def to_markdown(self) -> str:
        """Exports table to GitHub-flavored Markdown."""
        if not self.rows and not self.headers:
            return ""

        effective_headers = self.headers if self.headers else [f"Col {i+1}" for i in range(len(self.rows[0]) if self.rows else 0)]
        header_line = "| " + " | ".join(h.replace("\n", " ").strip() for h in effective_headers) + " |"
        sep_line = "| " + " | ".join("---" for _ in effective_headers) + " |"
        
        row_lines = []
        for r in self.rows:
            padded_row = r + [""] * (len(effective_headers) - len(r))
            row_lines.append("| " + " | ".join(c.replace("\n", " ").strip() for c in padded_row[:len(effective_headers)]) + " |")

        return "\n".join([header_line, sep_line] + row_lines)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "table_id": self.table_id,
            "page_number": self.page_number,
            "headers": self.headers,
            "rows": self.rows,
            "row_count": len(self.rows),
            "col_count": len(self.headers) if self.headers else (len(self.rows[0]) if self.rows else 0),
            "bbox": self.bbox,
            "caption": self.caption,
            "confidence": self.confidence,
            "csv_data": self.to_csv(),
            "json_data": self.to_json(),
            "markdown": self.to_markdown(),
            "cells": [c.to_dict() for c in self.cells],
            "merged_cells": self.merged_cells,
            "metadata": self.metadata
        }


class TableExtractionService:
    """
    Multimodal Table Extraction Service for INFERA.
    
    Orchestrates PP-StructureV3 layout analysis, PyMuPDF digital table parsing,
    OpenCV morphological cell structure reconstruction, and Markdown table extraction.
    Exports cleanly to CSV, JSON records, HTML, and Markdown.
    """

    def __init__(self):
        self.pp_structure = PPStructureService(table_recovery=True)

    def extract_tables(
        self,
        file_path_or_bytes: Union[str, bytes],
        mime_type: Optional[str] = None,
        page_number: int = 1
    ) -> List[ExtractedTable]:
        """
        Universal table extraction entry point for PDFs, images, and documents.
        """
        if isinstance(file_path_or_bytes, str) and os.path.exists(file_path_or_bytes):
            ext = os.path.splitext(file_path_or_bytes)[1].lower()
            if ext == ".pdf" or mime_type == "application/pdf":
                return self.extract_tables_from_pdf(file_path_or_bytes)
            elif ext in [".png", ".jpg", ".jpeg", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"] or (mime_type and "image" in mime_type):
                return self.extract_tables_from_image(file_path_or_bytes, page_number=page_number)
            else:
                # Text file
                try:
                    with open(file_path_or_bytes, "r", encoding="utf-8", errors="ignore") as f:
                        text = f.read()
                    return self.extract_tables_from_text(text, page_number=page_number)
                except Exception:
                    return []
        elif isinstance(file_path_or_bytes, (bytes, bytearray)):
            img = AdvancedOpenCVEngine.load_image(file_path_or_bytes)
            return self.extract_tables_from_image(img, page_number=page_number)
        return []

    def extract_tables_from_pdf(self, pdf_path: str) -> List[ExtractedTable]:
        """
        Extracts tables from a PDF using PyMuPDF native table analysis, falling back
        to PP-StructureV3 / CV line detection for scanned pages.
        """
        extracted_tables: List[ExtractedTable] = []
        doc = fitz.open(pdf_path)

        for p_idx in range(len(doc)):
            page = doc[p_idx]
            page_num = p_idx + 1

            # 1. Native PyMuPDF table finder
            try:
                tabs = page.find_tables()
                if tabs and len(tabs.tables) > 0:
                    for t_idx, tab in enumerate(tabs.tables):
                        matrix = tab.extract()
                        if not matrix or len(matrix) == 0:
                            continue

                        # Clean cell values
                        cleaned_matrix = [[str(cell or "").strip() for cell in row] for row in matrix]
                        headers = cleaned_matrix[0]
                        rows = cleaned_matrix[1:] if len(cleaned_matrix) > 1 else []

                        cells: List[TableCell] = []
                        for r_idx, r_val in enumerate(cleaned_matrix):
                            for c_idx, c_val in enumerate(r_val):
                                cells.append(
                                    TableCell(
                                        row_idx=r_idx,
                                        col_idx=c_idx,
                                        text=c_val,
                                        is_header=(r_idx == 0)
                                    )
                                )

                        t_obj = ExtractedTable(
                            table_id=f"tbl_p{page_num}_{t_idx + 1}",
                            page_number=page_num,
                            headers=headers,
                            rows=rows,
                            cells=cells,
                            bbox={
                                "x": round(tab.bbox[0], 2),
                                "y": round(tab.bbox[1], 2),
                                "width": round(tab.bbox[2] - tab.bbox[0], 2),
                                "height": round(tab.bbox[3] - tab.bbox[1], 2)
                            },
                            confidence=0.98,
                            metadata={"method": "pymupdf_table_finder"}
                        )
                        extracted_tables.append(t_obj)
            except Exception as e:
                logger.debug(f"PyMuPDF native table search on page {page_num} raised: {e}")

            # 2. If no tables found natively, check text for markdown tables or scanned tables
            if not any(t.page_number == page_num for t in extracted_tables):
                page_text = str(page.get_text("text"))
                text_tables = self.extract_tables_from_text(page_text, page_number=page_num)
                if text_tables:
                    extracted_tables.extend(text_tables)
                elif len(page_text.strip()) < 100:
                    # Possibly a scanned page with image table
                    pix = page.get_pixmap(dpi=200)
                    img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                    if pix.n == 4:
                        img_bgr = cv2.cvtColor(img_data, cv2.COLOR_RGBA2BGR)
                    elif pix.n == 3:
                        img_bgr = cv2.cvtColor(img_data, cv2.COLOR_RGB2BGR)
                    else:
                        img_bgr = cv2.cvtColor(img_data, cv2.COLOR_GRAY2BGR)

                    img_tables = self.extract_tables_from_image(img_bgr, page_number=page_num)
                    extracted_tables.extend(img_tables)

        doc.close()
        return extracted_tables

    def extract_tables_from_image(
        self,
        image_input: Union[str, np.ndarray, bytes],
        page_number: int = 1,
        force_pp_structure: bool = False
    ) -> List[ExtractedTable]:
        """
        Extracts tables from an image using a fast morphological grid pre-check followed by
        PP-StructureV3 cell recovery when grid borders exist (skipping 45s overhead on non-table images).
        """
        img = AdvancedOpenCVEngine.load_image(image_input)

        # 1. Fast (<15ms) morphological grid check to avoid running 45s PP-Structure on non-table images
        morph_tables = self._extract_tables_morphological(img, page_number=page_number)
        if not morph_tables and not force_pp_structure:
            return []

        # 2. Run PP-StructureV3 only when grid structure is present or explicitly forced
        if self.pp_structure.is_available():
            try:
                from app.processing.extractors import run_sync_or_async
                res = run_sync_or_async(self.pp_structure.analyze_structure(img, page_number=page_number))
                tables: List[ExtractedTable] = []
                for reg in res.regions:
                    if reg.region_type.value == "table" if hasattr(reg.region_type, 'value') else reg.region_type == "table":
                        html = (reg.metadata or {}).get("html", "")
                        parsed = self._parse_html_table(html, page_number=page_number, bbox={"x": reg.x, "y": reg.y, "width": reg.width, "height": reg.height})
                        if parsed:
                            parsed.confidence = reg.confidence
                            tables.append(parsed)
                if tables:
                    return tables
            except Exception as e:
                logger.warning(f"PP-Structure extraction failed; using CV morphological fallback: {e}")

        return morph_tables

    def extract_tables_from_text(self, text: str, page_number: int = 1) -> List[ExtractedTable]:
        """
        Parses Markdown or pipe-separated tables from plain text.
        """
        tables: List[ExtractedTable] = []
        lines = text.split("\n")
        in_table = False
        current_table_lines: List[str] = []

        def flush_table():
            nonlocal in_table, current_table_lines
            if not current_table_lines:
                return
            t_obj = self._parse_markdown_table(current_table_lines, page_number, len(tables) + 1)
            if t_obj:
                tables.append(t_obj)
            current_table_lines = []
            in_table = False

        for line in lines:
            stripped = line.strip()
            if stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 2:
                in_table = True
                current_table_lines.append(stripped)
            elif in_table and re.match(r"^\|?\s*[-:]+[-| :]+\s*\|?$", stripped):
                current_table_lines.append(stripped)
            else:
                if in_table:
                    flush_table()

        if in_table:
            flush_table()

        return tables

    # ---------------- Internal Table Parsers ----------------

    def _parse_html_table(
        self,
        html: str,
        page_number: int,
        bbox: Optional[Dict[str, float]] = None
    ) -> Optional[ExtractedTable]:
        """
        Converts HTML `<table>...</table>` from PP-Structure into an ExtractedTable.
        """
        if not html or "<table" not in html.lower():
            return None

        # Regex-based lightweight HTML table parser
        rows_data: List[List[str]] = []
        headers_data: List[str] = []
        cells: List[TableCell] = []

        tr_matches = re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.DOTALL | re.IGNORECASE)
        for r_idx, tr_content in enumerate(tr_matches):
            td_th_matches = re.findall(r"<(td|th)[^>]*>(.*?)</\1>", tr_content, re.DOTALL | re.IGNORECASE)
            row_vals = []
            for c_idx, (tag, val) in enumerate(td_th_matches):
                clean_val = re.sub(r"<[^>]+>", "", val).strip()
                clean_val = clean_val.replace("&nbsp;", " ").replace("&amp;", "&")
                row_vals.append(clean_val)
                is_th = tag.lower() == "th" or r_idx == 0
                cells.append(
                    TableCell(
                        row_idx=r_idx,
                        col_idx=c_idx,
                        text=clean_val,
                        is_header=is_th
                    )
                )

            if r_idx == 0:
                headers_data = row_vals
            else:
                rows_data.append(row_vals)

        if not headers_data and not rows_data:
            return None

        return ExtractedTable(
            table_id=f"tbl_p{page_number}_{str(uuid.uuid4())[:8]}",
            page_number=page_number,
            headers=headers_data,
            rows=rows_data,
            cells=cells,
            bbox=bbox,
            html_source=html,
            metadata={"source": "pp_structure_html"}
        )

    def _parse_markdown_table(
        self,
        table_lines: List[str],
        page_number: int,
        idx: int
    ) -> Optional[ExtractedTable]:
        """
        Parses Markdown table lines into an ExtractedTable.
        """
        if len(table_lines) < 2:
            return None

        def split_row(line: str) -> List[str]:
            raw = line.strip()
            if raw.startswith("|"):
                raw = raw[1:]
            if raw.endswith("|"):
                raw = raw[:-1]
            return [c.strip() for c in raw.split("|")]

        headers = split_row(table_lines[0])
        # Skip separator line if present (e.g. |---|---|)
        start_row = 1
        if len(table_lines) > 1 and re.match(r"^\|?\s*[-:]+[-| :]+\s*\|?$", table_lines[1].strip()):
            start_row = 2

        rows = []
        for l in table_lines[start_row:]:
            r_vals = split_row(l)
            if any(r_vals):
                rows.append(r_vals)

        cells = []
        for c_idx, h in enumerate(headers):
            cells.append(TableCell(row_idx=0, col_idx=c_idx, text=h, is_header=True))
        for r_idx, r in enumerate(rows):
            for c_idx, c in enumerate(r):
                cells.append(TableCell(row_idx=r_idx + 1, col_idx=c_idx, text=c, is_header=False))

        return ExtractedTable(
            table_id=f"tbl_md_p{page_number}_{idx}",
            page_number=page_number,
            headers=headers,
            rows=rows,
            cells=cells,
            confidence=1.0,
            metadata={"source": "markdown_text"}
        )

    def _extract_tables_morphological(
        self,
        img: np.ndarray,
        page_number: int
    ) -> List[ExtractedTable]:
        """
        OpenCV morphological line detector to locate table bounding boxes in images.
        """
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img.copy()
        inv_gray = cv2.bitwise_not(gray)
        thresh = cv2.adaptiveThreshold(inv_gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, -2)

        # Horizontal kernel
        h_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (max(1, img.shape[1] // 30), 1))
        h_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, h_kernel)

        # Vertical kernel
        v_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(1, img.shape[0] // 30)))
        v_lines = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, v_kernel)

        # Table grid mask
        table_grid = h_lines + v_lines
        contours, _ = cv2.findContours(table_grid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        tables: List[ExtractedTable] = []
        img_h, img_w = img.shape[:2]

        for c_idx, cnt in enumerate(contours):
            x, y, w_box, h_box = cv2.boundingRect(cnt)
            # Filter by minimum area (> 4% of image)
            if w_box > img_w * 0.2 and h_box > img_h * 0.08:
                t_obj = ExtractedTable(
                    table_id=f"tbl_cv_p{page_number}_{c_idx + 1}",
                    page_number=page_number,
                    headers=["Column 1", "Column 2"],
                    rows=[["[Visual table detected via OpenCV grid]"]],
                    bbox={"x": float(x), "y": float(y), "width": float(w_box), "height": float(h_box)},
                    confidence=0.85,
                    metadata={"method": "morphological_grid"}
                )
                tables.append(t_obj)

        return tables
