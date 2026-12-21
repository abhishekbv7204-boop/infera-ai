import os
import re
import uuid
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field, asdict

import pymupdf as fitz  # PyMuPDF

from app.processing.image_quality import ImageQualityAnalyzer
from app.services.document_classification_service import DocumentClassificationService, DOCUMENT_CATEGORIES
from app.ai.ocr_model_router import OCRModelRouter
from app.processing.extractors import run_sync_or_async

logger = logging.getLogger(__name__)


@dataclass
class BoundingBox:
    x: float
    y: float
    width: float
    height: float

    def to_dict(self) -> Dict[str, float]:
        return {
            "x": round(self.x, 2),
            "y": round(self.y, 2),
            "width": round(self.width, 2),
            "height": round(self.height, 2)
        }


@dataclass
class DocumentElement:
    id: str
    element_type: str  # 'heading', 'paragraph', 'table', 'list_item', 'header', 'footer', 'caption', 'ocr_region'
    text: str
    page_number: int
    reading_order_index: int
    level: Optional[int] = None  # 1 for H1, 2 for H2, etc.
    bbox: Optional[Dict[str, float]] = None
    confidence: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "element_type": self.element_type,
            "text": self.text,
            "page_number": self.page_number,
            "reading_order_index": self.reading_order_index,
            "level": self.level,
            "bbox": self.bbox,
            "confidence": self.confidence,
            "metadata": self.metadata
        }


@dataclass
class DocumentSection:
    id: str
    title: str
    level: int
    page_number: int
    elements: List[DocumentElement] = field(default_factory=list)
    children: List['DocumentSection'] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "level": self.level,
            "page_number": self.page_number,
            "elements": [e.to_dict() for e in self.elements],
            "children": [c.to_dict() for c in self.children]
        }


@dataclass
class ParsedPage:
    page_number: int
    width: float
    height: float
    text: str
    elements: List[DocumentElement] = field(default_factory=list)
    reading_order: List[str] = field(default_factory=list)
    tables: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "page_number": self.page_number,
            "width": self.width,
            "height": self.height,
            "text": self.text,
            "elements": [e.to_dict() for e in self.elements],
            "reading_order": self.reading_order,
            "tables": self.tables,
            "metadata": self.metadata
        }


@dataclass
class ParsedDocument:
    document_id: str
    document_name: str
    document_type: str
    total_pages: int
    pages: List[ParsedPage] = field(default_factory=list)
    hierarchy: List[DocumentSection] = field(default_factory=list)
    elements: List[DocumentElement] = field(default_factory=list)
    full_text: str = ""
    tables: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document_id": self.document_id,
            "document_name": self.document_name,
            "document_type": self.document_type,
            "total_pages": self.total_pages,
            "pages": [p.to_dict() for p in self.pages],
            "hierarchy": [h.to_dict() for h in self.hierarchy],
            "elements_count": len(self.elements),
            "full_text_length": len(self.full_text),
            "tables_count": len(self.tables),
            "metadata": self.metadata
        }


class UniversalDocumentParser:
    """
    Universal Multimodal Document Intelligence Parser for INFERA.
    
    Transforms raw files (PDFs, scanned PDFs, images, handwritten notes, printed docs,
    medical reports, prescriptions, invoices, tables) into structured, hierarchy-aware,
    reading-order sorted document models with bounding-box spatial coordinates.
    """

    def __init__(self):
        self.classifier = DocumentClassificationService()
        self.quality_analyzer = ImageQualityAnalyzer()
        self.ocr_router = OCRModelRouter()

    def parse_file(
        self,
        file_path: str,
        document_id: Optional[str] = None,
        mime_type: Optional[str] = None,
        original_name: Optional[str] = None
    ) -> ParsedDocument:
        """
        Universal dispatch entry point. Automatically routes and parses any supported file type.
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document file not found: {file_path}")

        doc_id = document_id or str(uuid.uuid4())
        doc_name = original_name or os.path.basename(file_path)
        ext = os.path.splitext(file_path)[1].lower()

        if ext == ".pdf" or mime_type == "application/pdf":
            return self.parse_pdf(file_path, doc_id, doc_name)
        elif ext in [".png", ".jpg", ".jpeg", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"] or (mime_type and "image" in mime_type):
            return self.parse_image(file_path, doc_id, doc_name, mime_type)
        else:
            # Fallback to text parsing
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                return self.parse_text(content, doc_id, doc_name)
            except Exception as e:
                logger.error(f"Text fallback parse failed for {file_path}: {e}")
                return self._create_empty_parsed_doc(doc_id, doc_name, "document")

    def parse_pdf(
        self,
        file_path: str,
        document_id: str,
        document_name: str
    ) -> ParsedDocument:
        """
        Parses PDF documents with native PyMuPDF structure extraction, multi-column reading order,
        and fallback to OCR for scanned pages.
        """
        pdf = fitz.open(file_path)
        total_pages = len(pdf)

        parsed_pages: List[ParsedPage] = []
        all_elements: List[DocumentElement] = []
        all_tables: List[Dict[str, Any]] = []
        full_text_parts: List[str] = []

        # Determine document classification
        sample_text = ""
        for i in range(min(2, total_pages)):
            sample_text += " " + str(pdf[i].get_text("text"))

        st_lower = sample_text.lower()
        if any(w in st_lower for w in ["rx", "prescription", "doctor", "dosage"]):
            doc_type = "medical_prescription"
        elif any(w in st_lower for w in ["invoice", "bill to", "total amount", "tax"]):
            doc_type = "invoice"
        else:
            doc_type = "printed_document"

        global_reading_order_idx = 0

        for p_idx in range(total_pages):
            page = pdf[p_idx]
            page_num = p_idx + 1
            page_width = float(page.rect.width)
            page_height = float(page.rect.height)

            # Try PyMuPDF native block extraction
            blocks = page.get_text("blocks")  # (x0, y0, x1, y1, "text", block_no, block_type)
            page_elements: List[DocumentElement] = []

            # Check if page is scanned or empty
            has_native_text = any(b[4].strip() for b in blocks if len(b) > 6 and b[6] == 0 and isinstance(b[4], str))

            if not has_native_text:
                # Scanned page - render image and route through OCR
                pix = page.get_pixmap(dpi=200)
                import numpy as np
                import cv2
                img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                if pix.n == 4:
                    img_bgr = cv2.cvtColor(img_data, cv2.COLOR_RGBA2BGR)
                elif pix.n == 3:
                    img_bgr = cv2.cvtColor(img_data, cv2.COLOR_RGB2BGR)
                else:
                    img_bgr = cv2.cvtColor(img_data, cv2.COLOR_GRAY2BGR)

                ocr_resp = run_sync_or_async(self.ocr_router.route_and_execute(img_bgr, document_type=doc_type))
                
                # Convert OCR regions to elements
                for r in (ocr_resp.regions or []):
                    global_reading_order_idx += 1
                    el = DocumentElement(
                        id=f"el_p{page_num}_{global_reading_order_idx}",
                        element_type=r.region_type.value if hasattr(r.region_type, 'value') else str(r.region_type),
                        text=r.text,
                        page_number=page_num,
                        reading_order_index=global_reading_order_idx,
                        bbox={"x": r.x, "y": r.y, "width": r.width, "height": r.height},
                        confidence=r.confidence,
                        metadata={"source": "ocr", "model": ocr_resp.model_name}
                    )
                    page_elements.append(el)
                page_text = ocr_resp.extracted_text
            else:
                # Native PDF blocks - perform geometric column-aware reading order sorting
                blocks_typed: List[Tuple[Any, ...]] = [tuple(b) for b in blocks if isinstance(b, (list, tuple))]
                sorted_blocks = self._sort_blocks_by_reading_order(blocks_typed, page_width)

                for b in sorted_blocks:
                    b_text = b[4].strip()
                    if not b_text:
                        continue

                    bx0, by0, bx1, by1 = b[0], b[1], b[2], b[3]
                    bw = bx1 - bx0
                    bh = by1 - by0

                    # Classify block type
                    el_type, level = self._classify_text_block(b_text, bh, page_height)
                    global_reading_order_idx += 1

                    element = DocumentElement(
                        id=f"el_p{page_num}_{global_reading_order_idx}",
                        element_type=el_type,
                        text=b_text,
                        page_number=page_num,
                        reading_order_index=global_reading_order_idx,
                        level=level,
                        bbox={
                            "x": round(bx0, 2),
                            "y": round(by0, 2),
                            "width": round(bw, 2),
                            "height": round(bh, 2)
                        },
                        confidence=1.0,
                        metadata={"block_no": b[5], "type": b[6]}
                    )
                    page_elements.append(element)

                page_text = "\n\n".join(e.text for e in page_elements)

            # PyMuPDF Table Finder extraction if available
            page_tables = []
            try:
                tabs = page.find_tables()
                if tabs and len(tabs.tables) > 0:
                    for t_idx, tab in enumerate(tabs.tables):
                        df_rows = tab.extract()
                        if df_rows and len(df_rows) > 0:
                            headers = [str(c or "").strip() for c in df_rows[0]]
                            rows = [[str(c or "").strip() for c in r] for r in df_rows[1:]]
                            tb_dict = {
                                "id": f"tbl_p{page_num}_{t_idx + 1}",
                                "page_number": page_num,
                                "bbox": {
                                    "x": round(tab.bbox[0], 2),
                                    "y": round(tab.bbox[1], 2),
                                    "width": round(tab.bbox[2] - tab.bbox[0], 2),
                                    "height": round(tab.bbox[3] - tab.bbox[1], 2)
                                },
                                "headers": headers,
                                "rows": rows,
                                "row_count": len(rows),
                                "col_count": len(headers)
                            }
                            page_tables.append(tb_dict)
                            all_tables.append(tb_dict)
            except Exception as tab_err:
                logger.debug(f"PyMuPDF table detection: {tab_err}")

            parsed_p = ParsedPage(
                page_number=page_num,
                width=page_width,
                height=page_height,
                text=page_text,
                elements=page_elements,
                reading_order=[e.id for e in page_elements],
                tables=page_tables,
                metadata={"elements_count": len(page_elements)}
            )
            parsed_pages.append(parsed_p)
            all_elements.extend(page_elements)
            full_text_parts.append(page_text)

        pdf.close()

        full_doc_text = "\n\n".join(full_text_parts)
        hierarchy = self._build_document_hierarchy(all_elements)

        return ParsedDocument(
            document_id=document_id,
            document_name=document_name,
            document_type=doc_type,
            total_pages=total_pages,
            pages=parsed_pages,
            hierarchy=hierarchy,
            elements=all_elements,
            full_text=full_doc_text,
            tables=all_tables,
            metadata={
                "parser": "UniversalDocumentParser",
                "format": "pdf",
                "classification": doc_type
            }
        )

    def parse_image(
        self,
        image_path: str,
        document_id: str,
        document_name: str,
        mime_type: Optional[str] = None
    ) -> ParsedDocument:
        """
        Parses images, prescriptions, handwritten notes, invoices, receipts, and charts.
        Extracts image quality, performs OpenCV enhancement, classifies document,
        runs OCR, and structures text elements.
        """
        import cv2

        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image file at {image_path}")

        h, w = img.shape[:2]

        # 1. Quality Analysis
        quality_report = self.quality_analyzer.evaluate(img)

        # 2. Document Classification
        try:
            success, enc_buf = cv2.imencode(".png", img)
            img_bytes = enc_buf.tobytes() if success else b""
            classification_res = run_sync_or_async(self.classifier.classify(img_bytes)) if img_bytes else None
            doc_type = getattr(classification_res, "category", "general_text") if classification_res else "general_text"
        except Exception:
            doc_type = "general_text"

        # 3. Intelligent OCR Execution via Router
        ocr_response = run_sync_or_async(self.ocr_router.route_and_execute(img, document_type=doc_type))

        page_elements: List[DocumentElement] = []
        for idx, reg in enumerate(ocr_response.regions or []):
            el_type = reg.region_type.value if hasattr(reg.region_type, 'value') else str(reg.region_type)
            page_elements.append(
                DocumentElement(
                    id=f"el_p1_{idx + 1}",
                    element_type=el_type,
                    text=reg.text,
                    page_number=1,
                    reading_order_index=idx + 1,
                    bbox={"x": reg.x, "y": reg.y, "width": reg.width, "height": reg.height},
                    confidence=reg.confidence,
                    metadata={"model": ocr_response.model_name}
                )
            )

        # Build single page model
        parsed_page = ParsedPage(
            page_number=1,
            width=float(w),
            height=float(h),
            text=ocr_response.extracted_text,
            elements=page_elements,
            reading_order=[e.id for e in page_elements],
            tables=[],
            metadata={
                "quality_score": getattr(quality_report, "overall_score", 85.0),
                "lighting": getattr(quality_report, "lighting", "good"),
                "sharpness": getattr(quality_report, "sharpness", "sharp")
            }
        )

        hierarchy = self._build_document_hierarchy(page_elements)

        return ParsedDocument(
            document_id=document_id,
            document_name=document_name,
            document_type=doc_type,
            total_pages=1,
            pages=[parsed_page],
            hierarchy=hierarchy,
            elements=page_elements,
            full_text=ocr_response.extracted_text,
            tables=[],
            metadata={
                "parser": "UniversalDocumentParser",
                "format": "image",
                "classification": doc_type,
                "quality": quality_report,
                "ocr_model": ocr_response.model_name
            }
        )

    def parse_text(
        self,
        text: str,
        document_id: str,
        document_name: str
    ) -> ParsedDocument:
        """
        Parses raw text, markdown, or plain text documents into structured sections and elements.
        """
        lines = text.split("\n")
        elements: List[DocumentElement] = []
        curr_idx = 0

        current_para: List[str] = []

        def flush_para():
            nonlocal curr_idx, current_para
            if not current_para:
                return
            p_text = "\n".join(current_para).strip()
            current_para = []
            if p_text:
                curr_idx += 1
                elements.append(
                    DocumentElement(
                        id=f"el_p1_{curr_idx}",
                        element_type="paragraph",
                        text=p_text,
                        page_number=1,
                        reading_order_index=curr_idx,
                        confidence=1.0
                    )
                )

        for line in lines:
            s_line = line.strip()
            if not s_line:
                flush_para()
                continue

            # Check heading
            if s_line.startswith("#"):
                flush_para()
                level = len(s_line) - len(s_line.lstrip("#"))
                h_text = s_line.lstrip("#").strip()
                curr_idx += 1
                elements.append(
                    DocumentElement(
                        id=f"el_p1_{curr_idx}",
                        element_type="heading",
                        text=h_text,
                        page_number=1,
                        reading_order_index=curr_idx,
                        level=min(level, 3),
                        confidence=1.0
                    )
                )
            elif s_line.startswith(("- ", "* ", "+ ")) or re.match(r"^\d+\.\s+", s_line):
                flush_para()
                curr_idx += 1
                elements.append(
                    DocumentElement(
                        id=f"el_p1_{curr_idx}",
                        element_type="list_item",
                        text=s_line,
                        page_number=1,
                        reading_order_index=curr_idx,
                        confidence=1.0
                    )
                )
            else:
                current_para.append(line)

        flush_para()

        parsed_page = ParsedPage(
            page_number=1,
            width=800.0,
            height=1000.0,
            text=text,
            elements=elements,
            reading_order=[e.id for e in elements],
            tables=[]
        )

        hierarchy = self._build_document_hierarchy(elements)

        return ParsedDocument(
            document_id=document_id,
            document_name=document_name,
            document_type="technical_document",
            total_pages=1,
            pages=[parsed_page],
            hierarchy=hierarchy,
            elements=elements,
            full_text=text,
            tables=[],
            metadata={"parser": "UniversalDocumentParser", "format": "text"}
        )

    # ---------------- Helper Methods ----------------

    def _sort_blocks_by_reading_order(
        self,
        blocks: List[Tuple],
        page_width: float
    ) -> List[Tuple]:
        """
        Sorts text blocks in human reading order.
        Detects multi-column layouts (e.g. 2-column or 3-column articles/reports)
        and orders column-by-column, top-to-bottom.
        """
        text_blocks = [b for b in blocks if b[6] == 0 and b[4].strip()]
        if not text_blocks:
            return []

        # Check for 2-column layout: examine x0 coordinates
        mid_x = page_width / 2.0
        left_col = []
        right_col = []
        full_width = []

        is_multi_column = False
        left_count = 0
        right_count = 0

        for b in text_blocks:
            bx0, by0, bx1, by1 = b[0], b[1], b[2], b[3]
            bw = bx1 - bx0
            if bw > page_width * 0.75:
                # Spans most of page (e.g. title or banner)
                continue
            if bx1 <= mid_x * 1.15:
                left_count += 1
            elif bx0 >= mid_x * 0.85:
                right_count += 1

        if left_count >= 2 and right_count >= 2:
            is_multi_column = True

        if is_multi_column:
            # Sort into header/full-width, left column, right column
            for b in text_blocks:
                bx0, by0, bx1, by1 = b[0], b[1], b[2], b[3]
                bw = bx1 - bx0
                if bw > page_width * 0.7:
                    full_width.append(b)
                elif (bx0 + bx1) / 2 < mid_x:
                    left_col.append(b)
                else:
                    right_col.append(b)

            # Sort each group top-to-bottom
            full_width.sort(key=lambda b: b[1])
            left_col.sort(key=lambda b: b[1])
            right_col.sort(key=lambda b: b[1])

            # Merge: full width banners at top, then left column, then right column, then full width at bottom
            top_banners = [b for b in full_width if b[1] < (left_col[0][1] if left_col else page_width)]
            bottom_banners = [b for b in full_width if b not in top_banners]

            return top_banners + left_col + right_col + bottom_banners
        else:
            # Single-column: sort primarily by y0 (allowing 4px threshold for same-line), then x0
            return sorted(text_blocks, key=lambda b: (round(b[1] / 6.0) * 6.0, b[0]))

    def _classify_text_block(
        self,
        text: str,
        block_height: float,
        page_height: float
    ) -> Tuple[str, Optional[int]]:
        """
        Classifies a block into heading (H1, H2, H3), list_item, table_row, or paragraph.
        """
        stripped = text.strip()
        lines = stripped.split("\n")
        first_line = lines[0].strip()

        # Markdown or numbered section
        if first_line.startswith("#"):
            level = len(first_line) - len(first_line.lstrip("#"))
            return "heading", min(level, 3)

        num_match = re.match(r"^(\d+(\.\d+)*)\s+([A-Za-z0-9\s\-_:]{3,80})$", first_line)
        if num_match:
            dots = num_match.group(1).count(".")
            level = min(dots + 1, 3)
            return "heading", level

        # All-caps short line
        if first_line.isupper() and 3 <= len(first_line) <= 60 and len(lines) <= 2:
            return "heading", 2

        # List item
        if first_line.startswith(("- ", "* ", "+ ", "• ")) or re.match(r"^\d+[\.\)]\s+", first_line):
            return "list_item", None

        # Table row
        if "|" in stripped and stripped.count("|") >= 2:
            return "table", None

        # Header / footer heuristic
        if len(lines) == 1 and len(stripped) <= 50:
            if re.match(r"^(Page\s+\d+|[0-9]+(\s*of\s*[0-9]+)?)$", stripped, re.IGNORECASE):
                return "footer", None

        return "paragraph", None

    def _build_document_hierarchy(
        self,
        elements: List[DocumentElement]
    ) -> List[DocumentSection]:
        """
        Organizes elements into a hierarchical section tree (H1 -> H2 -> H3 -> Elements).
        """
        root_sections: List[DocumentSection] = []
        current_h1: Optional[DocumentSection] = None
        current_h2: Optional[DocumentSection] = None

        for el in elements:
            if el.element_type == "heading":
                level = el.level or 2
                new_sec = DocumentSection(
                    id=f"sec_{el.id}",
                    title=el.text.split("\n")[0].strip(),
                    level=level,
                    page_number=el.page_number,
                    elements=[el]
                )

                if level == 1:
                    root_sections.append(new_sec)
                    current_h1 = new_sec
                    current_h2 = None
                elif level == 2:
                    if current_h1:
                        current_h1.children.append(new_sec)
                    else:
                        root_sections.append(new_sec)
                    current_h2 = new_sec
                else:  # level >= 3
                    if current_h2:
                        current_h2.children.append(new_sec)
                    elif current_h1:
                        current_h1.children.append(new_sec)
                    else:
                        root_sections.append(new_sec)
            else:
                # Content element - attach to deepest active section
                if current_h2:
                    current_h2.elements.append(el)
                elif current_h1:
                    current_h1.elements.append(el)
                else:
                    # Unsectioned leading element
                    if not root_sections:
                        intro_sec = DocumentSection(
                            id=f"sec_intro_{el.page_number}",
                            title="Overview",
                            level=1,
                            page_number=el.page_number
                        )
                        root_sections.append(intro_sec)
                        current_h1 = intro_sec
                    root_sections[-1].elements.append(el)

        return root_sections

    def _create_empty_parsed_doc(self, doc_id: str, doc_name: str, doc_type: str) -> ParsedDocument:
        return ParsedDocument(
            document_id=doc_id,
            document_name=doc_name,
            document_type=doc_type,
            total_pages=0,
            pages=[],
            hierarchy=[],
            elements=[],
            full_text="",
            tables=[],
            metadata={"status": "empty"}
        )
