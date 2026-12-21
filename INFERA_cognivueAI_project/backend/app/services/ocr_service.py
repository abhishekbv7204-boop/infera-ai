import os
import logging
from typing import List, Dict, Any, Optional
import pymupdf as fitz
from sqlalchemy.orm import Session
from app.models.domain import OCRRegion, Document, DocumentPage
from app.ai.provider import get_ai_provider

logger = logging.getLogger(__name__)

class OCRSpatialService:
    @staticmethod
    def extract_spatial_regions_from_pdf_page(page: fitz.Page, page_number: int, document_id: str, page_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Extracts spatial text blocks, headings, tables, and image regions from a PDF page
        with normalized coordinates (0.0 to 1.0) for frontend evidence highlighting.
        """
        regions: List[Dict[str, Any]] = []
        page_width = max(float(page.rect.width), 1.0)
        page_height = max(float(page.rect.height), 1.0)

        # 1. Detect Tables if available in PyMuPDF
        table_rects = []
        try:
            tables = page.find_tables()
            for t in (tables or []):
                bbox = t.bbox  # (x0, y0, x1, y1)
                table_rects.append(bbox)
                x = max(0.0, min(1.0, bbox[0] / page_width))
                y = max(0.0, min(1.0, bbox[1] / page_height))
                w = max(0.01, min(1.0, (bbox[2] - bbox[0]) / page_width))
                h = max(0.01, min(1.0, (bbox[3] - bbox[1]) / page_height))
                
                # Extract simple text from table
                table_text = ""
                try:
                    df_text = "\n".join([" | ".join([str(c or "") for c in row]) for row in t.extract()])
                    table_text = df_text
                except Exception:
                    table_text = str(page.get_text("text", clip=bbox))

                regions.append({
                    "document_id": document_id,
                    "page_id": page_id,
                    "page_number": page_number,
                    "text": table_text.strip() or "[Structured Table]",
                    "region_type": "table",
                    "confidence": 0.96,
                    "x": round(x, 4),
                    "y": round(y, 4),
                    "width": round(w, 4),
                    "height": round(h, 4),
                    "metadata": {"rows": len(t.extract()) if hasattr(t, "extract") else 0}
                })
        except Exception as e:
            logger.debug(f"Table finder skipped: {e}")

        # 2. Detect Embedded Images & Figures
        try:
            for img_info in page.get_image_info():
                bbox = img_info.get("bbox")
                if bbox and len(bbox) == 4:
                    x = max(0.0, min(1.0, bbox[0] / page_width))
                    y = max(0.0, min(1.0, bbox[1] / page_height))
                    w = max(0.01, min(1.0, (bbox[2] - bbox[0]) / page_width))
                    h = max(0.01, min(1.0, (bbox[3] - bbox[1]) / page_height))
                    img_idx = img_info.get("number", 0) + 1
                    regions.append({
                        "document_id": document_id,
                        "page_id": page_id,
                        "page_number": page_number,
                        "text": f"[Embedded Visual Figure / Diagram #{img_idx}]",
                        "region_type": "diagram",
                        "confidence": 0.95,
                        "x": round(x, 4),
                        "y": round(y, 4),
                        "width": round(w, 4),
                        "height": round(h, 4),
                        "metadata": {"image_index": img_idx, "width": img_info.get("width"), "height": img_info.get("height")}
                    })
        except Exception as e:
            logger.debug(f"Image info extraction skipped: {e}")

        # 3. Extract Text Blocks & Headings
        blocks = page.get_text("blocks")
        for b in blocks:
            x0, y0, x1, y1, text, block_no, block_type = b
            text_clean = text.strip() if isinstance(text, str) else ""
            if not text_clean and block_type == 0:
                continue

            fx0, fy0, fx1, fy1 = float(x0), float(y0), float(x1), float(y1)

            # Check if block falls inside an already-detected table
            inside_table = False
            for tr in table_rects:
                if fx0 >= tr[0] - 5 and fy0 >= tr[1] - 5 and fx1 <= tr[2] + 5 and fy1 <= tr[3] + 5:
                    inside_table = True
                    break
            if inside_table:
                continue

            x = max(0.0, min(1.0, fx0 / page_width))
            y = max(0.0, min(1.0, fy0 / page_height))
            w = max(0.01, min(1.0, (fx1 - fx0) / page_width))
            h = max(0.01, min(1.0, (fy1 - fy0) / page_height))

            if block_type == 1:
                # Image block / Diagram
                regions.append({
                    "document_id": document_id,
                    "page_id": page_id,
                    "page_number": page_number,
                    "text": "[Embedded Visual / Diagram / Graphic]",
                    "region_type": "diagram",
                    "confidence": 0.90,
                    "x": round(x, 4),
                    "y": round(y, 4),
                    "width": round(w, 4),
                    "height": round(h, 4),
                    "metadata": {"block_no": block_no}
                })
            else:
                # Text block - determine if heading or paragraph
                lines = [line.strip() for line in text_clean.split("\n") if line.strip()]
                is_heading = len(lines) == 1 and (len(text_clean) < 80 and (text_clean.isupper() or any(text_clean.startswith(p) for p in ["1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.", "Section", "Article", "Chapter", "#"])))
                
                regions.append({
                    "document_id": document_id,
                    "page_id": page_id,
                    "page_number": page_number,
                    "text": text_clean,
                    "region_type": "heading" if is_heading else "text",
                    "confidence": 0.98 if is_heading else 0.94,
                    "x": round(x, 4),
                    "y": round(y, 4),
                    "width": round(w, 4),
                    "height": round(h, 4),
                    "metadata": {"line_count": len(lines), "block_no": block_no}
                })

        return regions

    @staticmethod
    def extract_spatial_regions_from_image(text: str, document_id: str, width: int = 1000, height: int = 1000) -> List[Dict[str, Any]]:
        """
        Synthesizes normalized spatial regions for a standalone image by splitting text paragraphs
        and distributing them proportionally over the vertical coordinate space.
        """
        regions: List[Dict[str, Any]] = []
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        if not paragraphs:
            paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
        if not paragraphs:
            paragraphs = [text.strip() or "Image content"]

        total = len(paragraphs)
        step_h = 0.85 / max(total, 1)

        for idx, para in enumerate(paragraphs):
            y_pos = 0.05 + (idx * step_h)
            h_pos = min(step_h * 0.85, 0.25)
            
            is_table = "|" in para or "\t" in para
            is_header = len(para) < 60 and idx == 0

            regions.append({
                "document_id": document_id,
                "page_id": None,
                "page_number": 1,
                "text": para,
                "region_type": "table" if is_table else ("heading" if is_header else "text"),
                "confidence": 0.92,
                "x": 0.08,
                "y": round(y_pos, 4),
                "width": 0.84,
                "height": round(h_pos, 4),
                "metadata": {"paragraph_index": idx}
            })
        return regions

    @staticmethod
    def save_regions_to_db(db: Session, regions: List[Dict[str, Any]]) -> List[OCRRegion]:
        db_records = []
        for r in regions:
            rec = OCRRegion(
                document_id=r["document_id"],
                page_id=r.get("page_id"),
                page_number=r.get("page_number", 1),
                text=r["text"],
                region_type=r.get("region_type", "text"),
                confidence=r.get("confidence", 0.95),
                x=r.get("x", 0.0),
                y=r.get("y", 0.0),
                width=r.get("width", 1.0),
                height=r.get("height", 0.1),
                metadata_=r.get("metadata", {})
            )
            db.add(rec)
            db_records.append(rec)
        db.commit()
        return db_records

    @staticmethod
    def get_document_regions(db: Session, document_id: str, page_number: Optional[int] = None) -> List[OCRRegion]:
        query = db.query(OCRRegion).filter(OCRRegion.document_id == document_id)
        if page_number is not None:
            query = query.filter(OCRRegion.page_number == page_number)
        return query.order_by(OCRRegion.page_number.asc(), OCRRegion.y.asc()).all()

    @staticmethod
    async def ask_visual_question(db: Session, document: Document, question: str, page_number: int = 1) -> Dict[str, Any]:
        """
        Answers questions about a specific document page or image, cross-referencing OCR regions
        and visual layout.
        """
        # Fetch regions on this page
        regions = OCRSpatialService.get_document_regions(db, document.id, page_number)
        
        # If no regions yet and document has a local file, extract dynamically
        doc_path = getattr(document, "file_path", None) or os.path.join("uploads", getattr(document, "file_name", ""))
        if not regions and doc_path and os.path.exists(doc_path):
            try:
                pdf_doc = fitz.open(doc_path)
                if 0 <= (page_number - 1) < len(pdf_doc):
                    page = pdf_doc[page_number - 1]
                    extracted_regs = OCRSpatialService.extract_spatial_regions_from_pdf_page(
                        page=page,
                        page_number=page_number,
                        document_id=document.id
                    )
                    if extracted_regs:
                        regions = OCRSpatialService.save_regions_to_db(db, extracted_regs)
                pdf_doc.close()
            except Exception as e:
                logger.debug(f"Dynamic region extraction failed: {e}")

        # Build context
        clean_snippets = []
        for r in regions:
            if "OCR failed" not in r.text:
                clean_snippets.append(f"[{r.region_type.upper()} at ({r.x}, {r.y})]: {r.text}")
        context_text = "\n".join(clean_snippets)

        if not context_text or "OCR failed" in context_text:
            # Fallback to page text from DocumentPage
            page_rec = db.query(DocumentPage).filter(DocumentPage.document_id == document.id, DocumentPage.page_number == page_number).first()
            if page_rec and page_rec.text and "OCR failed" not in page_rec.text:
                context_text = page_rec.text

        # If still empty or user is asking about the whole document / summary
        from app.models.domain import DocumentChunk
        is_broad_query = any(k in question.lower() for k in ["explain the pdf", "explain the document", "what is this", "summarize", "overview"])
        if not context_text or is_broad_query:
            chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).limit(4).all()
            chunk_summary = "\n".join([c.content for c in chunks if c.content])
            if chunk_summary:
                context_text = (context_text + "\n\nDocument Summary & Key Sections:\n" + chunk_summary).strip()
            elif not context_text:
                context_text = f"Document '{document.name}' with {document.page_count} pages."

        provider = get_ai_provider()
        prompt = f"""You are Infera's Vision & OCR Evidence Specialist.
Analyze the following extracted visual & OCR layout evidence from Page {page_number} of document '{document.name}':

{context_text}

User Question: {question}

Provide a direct, accurate, and evidence-grounded answer based strictly on the text and visual components detected above.
Identify relevant region types (e.g. Table, Heading, Diagram) when answering.
If the evidence is insufficient, state clearly: "INSUFFICIENT_EVIDENCE: The detected regions do not contain sufficient detail to verify this."
"""
        response_text = await provider.generate_text(prompt)
        return {
            "document_id": document.id,
            "page_number": page_number,
            "question": question,
            "answer": response_text,
            "regions_count": len(regions),
            "evidence_snippets": [r.text[:120] for r in regions[:3] if "OCR failed" not in r.text]
        }
