import re
from typing import List, Dict, Any, Optional
from app.models.domain import ChunkType


class StructuredChunk:
    def __init__(
        self,
        content: str,
        chunk_type: ChunkType = ChunkType.TEXT,
        section: Optional[str] = None,
        page_number: Optional[int] = None,
        hierarchy_path: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        self.content = content.strip()
        self.chunk_type = chunk_type
        self.section = section
        self.page_number = page_number
        self.hierarchy_path = hierarchy_path
        self.metadata = metadata or {}
        if section and "section" not in self.metadata:
            self.metadata["section"] = section
        if page_number and "page_number" not in self.metadata:
            self.metadata["page_number"] = page_number
        if hierarchy_path and "hierarchy_path" not in self.metadata:
            self.metadata["hierarchy_path"] = hierarchy_path

    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "chunk_type": self.chunk_type.value if hasattr(self.chunk_type, "value") else str(self.chunk_type),
            "section": self.section,
            "page_number": self.page_number,
            "hierarchy_path": self.hierarchy_path,
            "metadata": self.metadata,
        }

    def __repr__(self):
        return f"<StructuredChunk type={self.chunk_type.value if hasattr(self.chunk_type, 'value') else self.chunk_type} p={self.page_number} section={self.section!r} len={len(self.content)}>"


def _is_table_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return False
    if stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 2:
        return True
    if re.match(r"^\|?\s*[-:]+[-| :]+\s*\|?$", stripped):
        return True
    return False


def _extract_heading(line: str) -> Optional[str]:
    stripped = line.strip()
    if not stripped or stripped.startswith("|") or stripped.count("|") >= 2:
        return None
    # Markdown heading: # Header, ## Header, etc.
    m_md = re.match(r"^(#{1,6})\s+(.+)$", stripped)
    if m_md:
        return m_md.group(2).strip()
    # Numbered section: 1. Introduction, 1.2 Architecture, Section 2: Requirements
    m_num = re.match(r"^(?:Section\s+\d+|[0-9]+(?:\.[0-9]+)*\.?)\s+([A-Za-z0-9\s\-_:]{3,60})$", stripped)
    if m_num:
        return stripped
    # All-caps short header (e.g. EXECUTIVE SUMMARY, SYSTEM REQUIREMENTS)
    if stripped.isupper() and 4 <= len(stripped) <= 60 and re.match(r"^[A-Z0-9\s\-_:]+$", stripped):
        return stripped
    return None


def _split_into_sentences(text: str) -> List[str]:
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'‘“])", text)
    result = []
    for s in sentences:
        s = s.strip()
        if s:
            result.append(s)
    return result if result else [text]


def structured_chunk_text(
    text: str,
    max_chunk_size: int = 1000,
    overlap: int = 150,
    page_number: Optional[int] = None
) -> List[StructuredChunk]:
    """
    Splits text into chunks preserving document structure, headings,
    and markdown/structured table content without splitting critical context.
    """
    if not text or not text.strip():
        return []

    lines = text.split("\n")
    chunks: List[StructuredChunk] = []

    current_section: Optional[str] = None
    current_text_buffer: List[str] = []
    current_table_lines: List[str] = []

    def flush_text_buffer():
        nonlocal current_text_buffer
        if not current_text_buffer:
            return
        combined_text = "\n".join(current_text_buffer).strip()
        current_text_buffer = []
        if not combined_text:
            return

        # Split into paragraphs
        paras = re.split(r"\n\s*\n", combined_text)
        current_chunk = ""

        for p in paras:
            p = p.strip()
            if not p:
                continue

            # If a single paragraph is longer than max_chunk_size, break down by sentences
            if len(p) > max_chunk_size:
                sentences = _split_into_sentences(p)
                for sentence in sentences:
                    if len(current_chunk) + len(sentence) > max_chunk_size and current_chunk:
                        chunks.append(
                            StructuredChunk(
                                content=current_chunk.strip(),
                                chunk_type=ChunkType.TEXT,
                                section=current_section,
                                page_number=page_number,
                                metadata={"section": current_section, "page_number": page_number}
                            )
                        )
                        # Clean sentence overlap
                        overlap_tail = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                        last_period = overlap_tail.find(". ")
                        if last_period != -1:
                            overlap_tail = overlap_tail[last_period + 2:]
                        current_chunk = (overlap_tail + " " + sentence).strip()
                    else:
                        current_chunk = (current_chunk + " " + sentence).strip() if current_chunk else sentence
            else:
                if len(current_chunk) + len(p) > max_chunk_size and current_chunk:
                    chunks.append(
                        StructuredChunk(
                            content=current_chunk.strip(),
                            chunk_type=ChunkType.TEXT,
                            section=current_section,
                            page_number=page_number,
                            metadata={"section": current_section, "page_number": page_number}
                        )
                    )
                    overlap_tail = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
                    last_period = overlap_tail.find(". ")
                    if last_period != -1:
                        overlap_tail = overlap_tail[last_period + 2:]
                    current_chunk = (overlap_tail + "\n\n" + p).strip()
                else:
                    current_chunk = (current_chunk + "\n\n" + p).strip() if current_chunk else p

        if current_chunk:
            chunks.append(
                StructuredChunk(
                    content=current_chunk.strip(),
                    chunk_type=ChunkType.TEXT,
                    section=current_section,
                    page_number=page_number,
                    metadata={"section": current_section, "page_number": page_number}
                )
            )

    def flush_table_lines():
        nonlocal current_table_lines
        if not current_table_lines:
            return
        table_content = "\n".join(current_table_lines).strip()
        current_table_lines = []
        if not table_content:
            return

        # Table-aware chunking: preserve header row across split table slices
        if len(table_content) > max_chunk_size and len(table_content.split("\n")) > 3:
            table_rows = table_content.split("\n")
            header_row = table_rows[0]
            sep_row = table_rows[1] if len(table_rows) > 1 and ("---" in table_rows[1]) else ""
            
            sub_chunk = [header_row]
            if sep_row:
                sub_chunk.append(sep_row)
            curr_len = len(header_row) + len(sep_row)

            start_idx = 2 if sep_row else 1
            for row in table_rows[start_idx:]:
                if curr_len + len(row) > max_chunk_size and len(sub_chunk) > (2 if sep_row else 1):
                    chunks.append(
                        StructuredChunk(
                            content="\n".join(sub_chunk).strip(),
                            chunk_type=ChunkType.TABLE,
                            section=current_section,
                            page_number=page_number,
                            metadata={"section": current_section, "page_number": page_number, "is_table": True}
                        )
                    )
                    sub_chunk = [header_row]
                    if sep_row:
                        sub_chunk.append(sep_row)
                    curr_len = len(header_row) + len(sep_row)
                sub_chunk.append(row)
                curr_len += len(row) + 1

            if len(sub_chunk) > (2 if sep_row else 1):
                chunks.append(
                    StructuredChunk(
                        content="\n".join(sub_chunk).strip(),
                        chunk_type=ChunkType.TABLE,
                        section=current_section,
                        page_number=page_number,
                        metadata={"section": current_section, "page_number": page_number, "is_table": True}
                    )
                )
        else:
            chunks.append(
                StructuredChunk(
                    content=table_content,
                    chunk_type=ChunkType.TABLE,
                    section=current_section,
                    page_number=page_number,
                    metadata={"section": current_section, "page_number": page_number, "is_table": True}
                )
            )

    for line in lines:
        heading = _extract_heading(line)
        if heading:
            flush_text_buffer()
            flush_table_lines()
            current_section = heading
            current_text_buffer.append(line)
            continue

        if _is_table_line(line):
            flush_text_buffer()
            current_table_lines.append(line)
        else:
            if current_table_lines:
                flush_table_lines()
            current_text_buffer.append(line)

    flush_text_buffer()
    flush_table_lines()

    return chunks


def semantic_chunk_text(text: str, max_chunk_size: int = 1000, overlap: int = 150) -> List[str]:
    """
    Maintains backward compatibility for semantic_chunk_text returning string contents.
    """
    structured_chunks = structured_chunk_text(text, max_chunk_size=max_chunk_size, overlap=overlap)
    return [c.content for c in structured_chunks]


# ---------------- Phase 3 Upgraded Chunking Functions ----------------

def hierarchical_chunk_document(
    parsed_sections: List[Any],
    document_title: str = "Document",
    max_chunk_size: int = 1000,
    overlap: int = 100
) -> List[StructuredChunk]:
    """
    Hierarchical Chunking: Document -> Section (H1) -> Subsection (H2/H3) -> Chunks.
    Preserves hierarchical breadcrumb paths (e.g., 'Document > Clinical Findings > Lab Results')
    and parent section linkages.
    """
    chunks: List[StructuredChunk] = []

    def traverse_section(section: Any, parent_path: str):
        sec_title = getattr(section, "title", str(section))
        current_path = f"{parent_path} > {sec_title}" if parent_path else sec_title

        # Process direct elements in this section
        elements = getattr(section, "elements", [])
        sec_text = "\n\n".join(getattr(e, "text", "") for e in elements if getattr(e, "text", ""))

        if sec_text:
            sub_chunks = structured_chunk_text(
                sec_text,
                max_chunk_size=max_chunk_size,
                overlap=overlap,
                page_number=getattr(section, "page_number", 1)
            )
            for sc in sub_chunks:
                sc.hierarchy_path = current_path
                sc.metadata["hierarchy_path"] = current_path
                sc.metadata["parent_section"] = sec_title
                chunks.append(sc)

        # Recursively process children
        children = getattr(section, "children", [])
        for child in children:
            traverse_section(child, current_path)

    for sec in parsed_sections:
        traverse_section(sec, document_title)

    return chunks


def table_aware_chunk_tables(
    tables: List[Any],
    document_id: Optional[str] = None
) -> List[StructuredChunk]:
    """
    Table-Aware Chunking: Dedicated chunking for structured tables.
    Renders clean Markdown tables with column headers and metadata to maximize
    table embedding and schema retrieval quality.
    """
    chunks: List[StructuredChunk] = []

    for idx, table in enumerate(tables):
        if hasattr(table, "to_markdown"):
            md_content = table.to_markdown()
            p_num = getattr(table, "page_number", 1)
            headers = getattr(table, "headers", [])
            row_count = len(getattr(table, "rows", []))
            tbl_id = getattr(table, "table_id", f"tbl_{idx+1}")
        elif isinstance(table, dict):
            # Dict representation
            p_num = table.get("page_number", 1)
            headers = table.get("headers", [])
            rows = table.get("rows", [])
            row_count = len(rows)
            tbl_id = table.get("id") or table.get("table_id") or f"tbl_{idx+1}"

            # Format to markdown
            if headers:
                md_lines = [
                    "| " + " | ".join(headers) + " |",
                    "| " + " | ".join(["---"] * len(headers)) + " |"
                ]
                for r in rows:
                    md_lines.append("| " + " | ".join(str(c) for c in r) + " |")
                md_content = "\n".join(md_lines)
            else:
                md_content = f"Table {tbl_id}: {row_count} rows"
        else:
            continue

        if md_content.strip():
            header_str = ", ".join(headers) if headers else "Tabular Data"
            chunk = StructuredChunk(
                content=f"[Table: {header_str}]\n{md_content}",
                chunk_type=ChunkType.TABLE,
                page_number=p_num,
                section="Extracted Table",
                metadata={
                    "table_id": tbl_id,
                    "page_number": p_num,
                    "headers": headers,
                    "row_count": row_count,
                    "is_table": True,
                    "document_id": document_id
                }
            )
            chunks.append(chunk)

    return chunks


def page_aware_chunk_document(
    pages: List[Dict[str, Any]],
    max_chunk_size: int = 1000,
    overlap: int = 150
) -> List[StructuredChunk]:
    """
    Page-Aware Chunking: Segments document page by page, ensuring chunks respect
    physical page boundaries and tag every chunk with its precise source page.
    """
    all_chunks: List[StructuredChunk] = []
    for p in pages:
        p_num = p.get("page_number", 1)
        text = p.get("text", "")
        if not text or not text.strip():
            continue

        p_chunks = structured_chunk_text(
            text,
            max_chunk_size=max_chunk_size,
            overlap=overlap,
            page_number=p_num
        )
        all_chunks.extend(p_chunks)

    return all_chunks
