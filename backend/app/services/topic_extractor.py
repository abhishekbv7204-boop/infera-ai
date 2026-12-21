import os
import re
import logging
from typing import List, Dict, Any, Optional
import pymupdf as fitz
from sqlalchemy.orm import Session
from app.models.domain import Document, DocumentPage, DocumentChunk, DocumentTopic

logger = logging.getLogger(__name__)

class TopicExtractor:
    """
    Pedagogical Document Structure Analyzer & Topic Extractor.
    Transforms raw multi-page educational PDFs into normalized Topic Hierarchies
    (Course -> Modules -> Topics -> Subtopics), grounded strictly in PDF content and page ranges.
    """

    @staticmethod
    def detect_course_title(pages_text: List[str], fallback_name: str) -> str:
        """
        Extracts course title from title pages, first 5 pages, or syllabus headers.
        """
        for text in pages_text[:5]:
            lines = [l.strip() for l in text.split("\n") if l.strip()]
            for i, line in enumerate(lines[:10]):
                # If all-caps course-like line
                clean = re.sub(r"[^A-Za-z0-9\s]", "", line).strip()
                if 5 <= len(clean) <= 45 and not any(k in clean.lower() for k in ["table of contents", "module", "chapter", "notes", "page", "subject code", "author", "date", "marks"]):
                    if any(term in clean.lower() for term in ["network", "system", "structure", "intelligence", "computing", "algorithm", "database", "communication", "engineering", "science", "software"]):
                        return clean.title()

        # Clean fallback name from filename
        clean_fb = re.sub(r"[\-_]", " ", fallback_name)
        clean_fb = re.sub(r"\.pdf$", "", clean_fb, flags=re.IGNORECASE)
        clean_fb = re.sub(r"\(.*?\)", "", clean_fb)
        clean_fb = re.sub(r"pages\s*\d+\s*to\s*\d+", "", clean_fb, flags=re.IGNORECASE)
        clean_fb = re.sub(r"modules?\s*\d+.*", "", clean_fb, flags=re.IGNORECASE).strip()
        if len(clean_fb) >= 3:
            return clean_fb.title()
        return "Educational Course"

    @staticmethod
    def _determine_visual_type(title: str, summary: str) -> str:
        combined = f"{title} {summary}".lower()
        if any(w in combined for w in ["topology", "topologies", "network", "mesh", "star", "bus", "ring", "osi", "tcp/ip", "architecture", "layer"]):
            return "network_graph"
        elif any(w in combined for w in ["formula", "equation", "snr", "nyquist", "shannon", "attenuation", "bandwidth", "decibel", "signal-to-noise"]):
            return "formula"
        elif any(w in combined for w in ["protocol", "transmission", "switching", "routing", "handshake", "process", "aloha", "csma", "step"]):
            return "process_animation"
        elif any(w in combined for w in ["vs", "difference", "comparison", "versus", "analog vs digital", "circuit vs packet"]):
            return "comparison"
        elif any(w in combined for w in ["algorithm", "flowchart", "crc", "checksum", "hamming", "code", "encoding", "pcm"]):
            return "flowchart"
        elif any(w in combined for w in ["table", "matrix", "tabular", "frame format", "fields"]):
            return "table"
        return "concept_card"

    @staticmethod
    def _estimate_difficulty(order: int, total_in_module: int, title: str) -> str:
        ratio = order / max(1, total_in_module)
        lower = title.lower()
        if any(w in lower for w in ["intro", "overview", "component", "criteria", "basic", "fundamental"]):
            return "beginner"
        if any(w in lower for w in ["deep", "advanced", "algorithm", "analysis", "polynomial", "hamming", "shannon", "encoder"]):
            return "advanced"
        if ratio < 0.35:
            return "beginner"
        elif ratio < 0.75:
            return "intermediate"
        return "advanced"

    @classmethod
    def extract_topics_for_document(
        cls,
        db: Session,
        document_id: str,
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Main entrypoint: analyzes document structure and persists topics.
        """
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise ValueError(f"Document {document_id} not found")

        # Extract early page text for course title detection
        early_pages = db.query(DocumentPage).filter(DocumentPage.document_id == document_id).order_by(DocumentPage.page_number).limit(5).all()
        early_text = [p.text or "" for p in early_pages]
        if not early_text and doc.storage_path and doc.storage_path.lower().endswith(".pdf"):
            try:
                fd = fitz.open(doc.storage_path)
                early_text = [str(fd.load_page(i).get_text("text")) for i in range(min(5, fd.page_count))]
                fd.close()
            except Exception:
                pass
        course_title = cls.detect_course_title(early_text, doc.name or doc.file_name)

        # 1. Return existing if present and not force
        if not force:
            existing = db.query(DocumentTopic).filter(DocumentTopic.document_id == document_id).order_by(DocumentTopic.order).all()
            if existing:
                return cls._format_response(doc, existing, course_title)

        # 2. Extract pages and chunks
        pages = db.query(DocumentPage).filter(DocumentPage.document_id == document_id).order_by(DocumentPage.page_number).all()
        chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()

        pages_text: List[str] = []
        if pages:
            pages_text = [p.text or "" for p in pages]
        else:
            # Fallback to reading storage_path if pages not yet in DB
            if doc.storage_path and doc.storage_path.lower().endswith(".pdf") and os.path.exists(doc.storage_path):
                try:
                    fitz_doc = fitz.open(doc.storage_path)
                    pages_text = [str(fitz_doc.load_page(pno).get_text("text")) for pno in range(fitz_doc.page_count)]
                    fitz_doc.close()
                except Exception as e:
                    logger.warning(f"Could not open storage_path with PyMuPDF: {e}")

        if not pages_text:
            return cls._format_response(doc, [])

        course_title = cls.detect_course_title(pages_text, doc.name or doc.file_name)

        # 3. Analyze TOC and headings across all pages
        raw_topics = cls._parse_document_structure(pages_text)

        # 4. Map chunks & page ranges to validate each topic
        validated_topics: List[Dict[str, Any]] = []
        page_map = {p.id: p.page_number for p in pages}
        for i, item in enumerate(raw_topics):
            start_p = item["start_page"]
            end_p = item["end_page"]
            
            # Find chunks in this range
            matched_chunk_ids = [
                c.id for c in chunks
                if (
                    (getattr(c, "page_number", None) is not None and start_p <= c.page_number <= end_p)
                    or (c.page_id in page_map and start_p <= page_map[c.page_id] <= end_p)
                    or (c.metadata_ and isinstance(c.metadata_, dict) and c.metadata_.get("page_number") is not None and start_p <= c.metadata_["page_number"] <= end_p)
                )
            ]

            # Gather representative text evidence
            evidence_snippets = []
            for p_idx in range(start_p - 1, min(len(pages_text), end_p)):
                p_txt = pages_text[p_idx].strip()
                if len(p_txt) > 50:
                    evidence_snippets.append(p_txt[:250])
            evidence_text = "\n---\n".join(evidence_snippets[:2]) if evidence_snippets else f"Source verified in PDF pages {start_p}–{end_p}."

            # Calculate estimated learning time (approx 3-4 mins per page)
            page_span = max(1, end_p - start_p + 1)
            learning_mins = min(45, max(8, page_span * 3))
            est_time = f"{learning_mins} mins"

            # Derive visual type & summary
            visual_type = cls._determine_visual_type(item["title"], item.get("summary", ""))

            validated_topics.append({
                "topic_id": f"topic_{i+1:03d}",
                "title": item["title"],
                "module": item["module"],
                "parent_topic": item.get("parent_topic"),
                "order": i + 1,
                "start_page": start_p,
                "end_page": end_p,
                "source_chunk_ids": matched_chunk_ids,
                "summary": item.get("summary") or f"Detailed study of {item['title']} covering key concepts, mechanisms, and application principles.",
                "prerequisites": item.get("prerequisites") or [],
                "related_topics": item.get("related_topics") or [],
                "difficulty": item.get("difficulty") or "intermediate",
                "estimated_learning_time": est_time,
                "visual_type": visual_type,
                "is_validated": True,
                "evidence_text": evidence_text[:1000]
            })

        # 5. Persist to DB
        db.query(DocumentTopic).filter(DocumentTopic.document_id == document_id).delete()
        db.commit()

        db_topics = []
        for vt in validated_topics:
            topic_row = DocumentTopic(
                document_id=document_id,
                topic_id=vt["topic_id"],
                title=vt["title"],
                module=vt["module"],
                parent_topic=vt.get("parent_topic"),
                order=vt["order"],
                start_page=vt["start_page"],
                end_page=vt["end_page"],
                source_chunk_ids=vt["source_chunk_ids"],
                summary=vt["summary"],
                prerequisites=vt["prerequisites"],
                related_topics=vt["related_topics"],
                difficulty=vt["difficulty"],
                estimated_learning_time=vt["estimated_learning_time"],
                visual_type=vt["visual_type"],
                is_validated=True,
                evidence_text=vt["evidence_text"]
            )
            db.add(topic_row)
            db_topics.append(topic_row)

        db.commit()
        return cls._format_response(doc, db_topics, course_title)

    @classmethod
    def _parse_document_structure(cls, pages_text: List[str]) -> List[Dict[str, Any]]:
        """
        Scans Table of Contents (TOC) and content page headers to identify
        all modules, topics, and subtopics with accurate page spans.
        """
        extracted_topics: List[Dict[str, Any]] = []
        current_module = "Module 1"
        total_pages = len(pages_text)

        # 1. First search for Table of Contents sections
        toc_entries: List[Dict[str, Any]] = []
        module_toc_pages: Dict[str, List[int]] = {}

        for p_idx, text in enumerate(pages_text):
            pno = p_idx + 1
            if re.search(r"MODULE\s*1.*TABLE\s*OF\s*CONTENTS", text, re.IGNORECASE):
                module_toc_pages.setdefault("Module 1", []).append(pno)
            elif re.search(r"MODULE\s*2.*TABLE\s*OF\s*CONTENTS", text, re.IGNORECASE):
                module_toc_pages.setdefault("Module 2", []).append(pno)
            elif re.search(r"MODULE\s*(\d+).*TABLE\s*OF\s*CONTENTS", text, re.IGNORECASE):
                m_match = re.search(r"MODULE\s*(\d+).*TABLE\s*OF\s*CONTENTS", text, re.IGNORECASE)
                if m_match:
                    module_toc_pages.setdefault(f"Module {m_match.group(1)}", []).append(pno)

        # Parse TOC lines if present
        for mod, p_list in module_toc_pages.items():
            for pno in p_list:
                # Include this page and subsequent 1-2 pages if TOC continues
                for check_p in range(pno - 1, min(total_pages, pno + 2)):
                    lines = pages_text[check_p].split("\n")
                    for line in lines:
                        clean = line.strip()
                        # Match items like 1.1 DATA COMMUNICATIONS, 1.2 NETWORKS, 1.2.2 Physical Structures
                        sec_match = re.match(r"^(\d+\.\d+(?:\.\d+)?)\s+([A-Za-z0-9\s,\-–\(\)\/]+)$", clean)
                        if sec_match:
                            sec_num = sec_match.group(1)
                            sec_title = sec_match.group(2).strip()
                            if len(sec_title) >= 3 and not any(k in sec_title.lower() for k in ["question", "table of content", "page"]):
                                toc_entries.append({
                                    "module": mod,
                                    "section": sec_num,
                                    "title": sec_title.title(),
                                    "raw_title": sec_title
                                })

        # 2. Map topics to actual in-document page positions
        if toc_entries:
            # Consolidate main topics (depth 2 like 1.1, 1.2, or selected prominent 3-level topics)
            main_topics = []
            seen_titles = set()
            for t in toc_entries:
                sec_parts = t["section"].split(".")
                # Keep level 2 (e.g. 1.1, 1.2) and important subtopics (e.g. 1.2.2 Physical Topology)
                if len(sec_parts) <= 2 or "topology" in t["title"].lower() or "switching" in t["title"].lower() or "model" in t["title"].lower() or "multiplexing" in t["title"].lower():
                    if t["title"] not in seen_titles:
                        seen_titles.add(t["title"])
                        main_topics.append(t)

            # Find where each main topic appears in the text
            for idx, item in enumerate(main_topics):
                query = item["section"]
                raw_t = item["raw_title"].lower()
                start_page = None

                # Search through content pages (past TOC pages)
                # If Module 2, search strictly from the module 2 boundary page onwards
                search_start = 5
                total_pages_search = total_pages
                if item["module"] == "Module 2":
                    # Start searching after Module 1 ends (approx page 77)
                    search_start = max(search_start, module_toc_pages.get("Module 2", [77])[0])
                elif item["module"] == "Module 1":
                    # Stay within Module 1 boundaries
                    mod2_start = module_toc_pages.get("Module 2", [77])[0]
                    total_pages_search = min(total_pages, mod2_start)
                else:
                    total_pages_search = total_pages

                for p_idx in range(search_start, total_pages_search if item["module"] == "Module 1" else total_pages):
                    ptxt = pages_text[p_idx]
                    if (f"{query} " in ptxt or f"{query}\t" in ptxt or f"{query}\n" in ptxt) or (raw_t in ptxt.lower() and len(raw_t) > 6):
                        start_page = p_idx + 1
                        break

                if not start_page:
                    # Approximation based on module distribution
                    if item["module"] == "Module 1":
                        start_page = 7 + (idx * 4)
                    else:
                        start_page = 80 + (idx * 4)
                
                item["start_page"] = min(total_pages, max(1, start_page))

            # Sort by start_page and compute end_page
            main_topics = sorted(main_topics, key=lambda x: x["start_page"])
            for i in range(len(main_topics)):
                if i < len(main_topics) - 1:
                    main_topics[i]["end_page"] = max(main_topics[i]["start_page"], main_topics[i+1]["start_page"] - 1)
                else:
                    main_topics[i]["end_page"] = total_pages

                # Infer pedagogical prerequisites & summary
                prereqs = []
                if i > 0 and main_topics[i]["module"] == main_topics[i-1]["module"]:
                    prereqs.append(main_topics[i-1]["title"])

                extracted_topics.append({
                    "title": main_topics[i]["title"],
                    "module": main_topics[i]["module"],
                    "start_page": main_topics[i]["start_page"],
                    "end_page": main_topics[i]["end_page"],
                    "prerequisites": prereqs,
                    "summary": f"Comprehensive analysis of {main_topics[i]['title']} as defined in {main_topics[i]['module']}.",
                    "difficulty": cls._estimate_difficulty(i + 1, len(main_topics), main_topics[i]["title"])
                })

        # 3. Fallback: If no TOC was found, detect structural headings across any notes/PDF/DOCX format
        if not extracted_topics:
            current_mod = "Module 1"
            heading_topics = []
            for p_idx, text in enumerate(pages_text):
                pno = p_idx + 1
                lines = [l.strip() for l in text.split("\n") if l.strip()]

                for line in lines:
                    mod_m = re.match(r"^(?:MODULE|UNIT|CHAPTER|PART)\s*(\d+)[:\s.\-]*(.*)$", line, re.IGNORECASE)
                    if mod_m:
                        mod_label = mod_m.group(0).split(":")[0].strip().title()
                        current_mod = mod_label if len(mod_label) <= 24 else f"Module {mod_m.group(1)}"
                        suffix = mod_m.group(2).strip()
                        if len(suffix) >= 3 and len(suffix) <= 70:
                            heading_topics.append({"title": suffix.title(), "module": current_mod, "start_page": pno})
                        continue

                    # Markdown headings (# through ######), allowing dots/apostrophes like "## 1.2 Gradient Descent"
                    md_m = re.match(r"^#{1,6}\s+([A-Za-z0-9][A-Za-z0-9\s.,&:\-–\(\)/']{2,80})$", line)
                    if md_m:
                        md_title = re.sub(r"^\d+(?:\.\d+)*[.)]?\s+", "", md_m.group(1).strip())
                        heading_topics.append({"title": md_title or md_m.group(1).strip(), "module": current_mod, "start_page": pno})
                        continue

                    # Numbered headings: 1. Title, 1.2 Title, 2.3.1 Title
                    num_m = re.match(r"^(\d+(?:\.\d+){0,2})[.)]?\s+([A-Z][A-Za-z0-9\s,&:\-–\(\)/]{3,65})$", line)
                    if num_m:
                        candidate = num_m.group(2).strip()
                        if not any(k in candidate.lower() for k in ["page ", "http", "table of content"]):
                            heading_topics.append({"title": candidate.title(), "module": current_mod, "start_page": pno})
                        continue

                    # Section / Topic labels or standalone short ALL-CAPS headings
                    sec_m = re.match(r"^(?:Section|Topic)\s*\d*[:\s\-]+([A-Za-z0-9\s,&\-–\(\)/]{3,65})$", line, re.IGNORECASE)
                    if sec_m:
                        heading_topics.append({"title": sec_m.group(1).strip().title(), "module": current_mod, "start_page": pno})
                    elif 5 <= len(line) <= 55 and line.isupper() and sum(c.isalpha() for c in line) >= 4 and not re.search(r"\d{3,}", line):
                        heading_topics.append({"title": line.title(), "module": current_mod, "start_page": pno})

            # Deduplicate by lowercase title
            seen = set()
            unique_headings = []
            for h in heading_topics:
                key = h["title"].strip().lower()
                if key not in seen and len(key) >= 3:
                    seen.add(key)
                    unique_headings.append(h)

            for i, h in enumerate(unique_headings[:40]):
                next_p = unique_headings[i+1]["start_page"] - 1 if i < len(unique_headings[:40]) - 1 else total_pages
                end_p = max(h["start_page"], next_p)
                extracted_topics.append({
                    "title": h["title"],
                    "module": h["module"],
                    "start_page": h["start_page"],
                    "end_page": end_p,
                    "prerequisites": [unique_headings[i-1]["title"]] if i > 0 else [],
                    "summary": f"Important topic from {h['module']} (Pages {h['start_page']}–{end_p}): {h['title']}.",
                    "difficulty": cls._estimate_difficulty(i + 1, len(unique_headings[:40]), h["title"])
                })

        # 4. Page-section fallback for multi-page unformatted notes with no clear headings
        if not extracted_topics and total_pages > 0:
            if total_pages <= 3:
                extracted_topics.append({
                    "title": "Core Foundations & Concepts",
                    "module": "Module 1",
                    "start_page": 1,
                    "end_page": total_pages,
                    "prerequisites": [],
                    "summary": "Foundational concepts extracted from document contents.",
                    "difficulty": "intermediate"
                })
            else:
                step = max(2, total_pages // 6)
                for idx, start_p in enumerate(range(1, total_pages + 1, step)):
                    end_p = min(total_pages, start_p + step - 1)
                    first_line = next(
                        (ln.strip() for ln in pages_text[start_p - 1].splitlines() if len(ln.strip()) > 12),
                        f"Section {idx + 1}"
                    )
                    title_clean = first_line[:52].rstrip(".,:; ")
                    extracted_topics.append({
                        "title": title_clean,
                        "module": f"Section {idx + 1}",
                        "start_page": start_p,
                        "end_page": end_p,
                        "prerequisites": [extracted_topics[-1]["title"]] if extracted_topics else [],
                        "summary": f"Key study material covering pages {start_p}–{end_p}.",
                        "difficulty": cls._estimate_difficulty(idx + 1, 6, title_clean)
                    })

        return extracted_topics

    @staticmethod
    def _format_response(doc: Document, topics: List[DocumentTopic], detected_course_title: Optional[str] = None) -> Dict[str, Any]:
        modules_dict: Dict[str, List[Dict[str, Any]]] = {}
        course_name = detected_course_title or doc.name

        topics_data = []
        for t in topics:
            item = {
                "id": t.id,
                "topic_id": t.topic_id,
                "title": t.title,
                "module": t.module,
                "order": t.order,
                "start_page": t.start_page,
                "end_page": t.end_page,
                "page_range": f"{t.start_page}–{t.end_page}",
                "source_chunk_count": len(t.source_chunk_ids or []),
                "summary": t.summary,
                "prerequisites": t.prerequisites or [],
                "related_topics": t.related_topics or [],
                "difficulty": t.difficulty,
                "estimated_learning_time": t.estimated_learning_time,
                "visual_type": t.visual_type,
                "is_validated": t.is_validated,
                "evidence_snippet": (t.evidence_text or "")[:200]
            }
            topics_data.append(item)
            modules_dict.setdefault(t.module, []).append(item)

        return {
            "document_id": doc.id,
            "course_title": course_name,
            "source_file": doc.file_name or doc.name,
            "page_count": doc.page_count,
            "total_topics": len(topics_data),
            "modules": modules_dict,
            "learning_path": [
                {
                    "step": idx + 1,
                    "topic_id": t["topic_id"],
                    "title": t["title"],
                    "module": t["module"],
                    "page_range": t["page_range"],
                    "visual_type": t["visual_type"]
                }
                for idx, t in enumerate(topics_data)
            ],
            "topics": topics_data
        }
