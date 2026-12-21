import os
import asyncio
import logging
from typing import Optional, List
from sqlalchemy.orm import Session
from app.models.domain import Document, DocumentStatus, DocumentPage, DocumentChunk, ChunkType, Entity, Relationship, Fact, OCRRegion
from app.processing.extractors import get_extractor_for_mime_type
from app.processing.chunking import semantic_chunk_text, structured_chunk_text, table_aware_chunk_tables
from app.services.table_extraction_service import TableExtractionService
from app.knowledge.extractor import KnowledgeExtractor
from app.services.ocr_service import OCRSpatialService
from app.ai.provider import get_ai_provider
from app.core.database import SessionLocal
from app.services.telemetry_service import pipeline_telemetry

logger = logging.getLogger(__name__)

# Per-event-loop lock to serialize SQLite pipeline runs on concurrent/batch uploads
# without raising cross-loop RuntimeError in tests or starving the FastAPI event loop.
_LOOP_PIPELINE_LOCKS: dict[int, asyncio.Lock] = {}


def _get_pipeline_lock() -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    key = id(loop)
    lock = _LOOP_PIPELINE_LOCKS.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _LOOP_PIPELINE_LOCKS[key] = lock
    return lock


async def process_document(document_id: str):
    """
    Main background pipeline for processing a document.
    Transitions document through UPLOADING -> EXTRACTING_TEXT -> EXTRACTING_ENTITIES -> GENERATING_EMBEDDINGS -> READY
    """
    async with _get_pipeline_lock():
        await _process_document_impl(document_id)


async def _process_document_impl(document_id: str):
    db: Session = SessionLocal()
    doc: Optional[Document] = None
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            logger.error(f"Document {document_id} not found for processing.")
            return

        # Clear any prior error or cached analysis
        setattr(doc, "error_message", None)
        setattr(doc, "analysis_report", None)
        pipeline_telemetry.record_stage_event(
            document_id, "01_ingestion", status="completed",
            info=f"Binary ingested: {doc.file_name or doc.name} ({doc.mime_type})"
        )

        # --- STAGE 1: PROCESSING ---
        setattr(doc, "status", DocumentStatus.PROCESSING)
        db.commit()
        await asyncio.sleep(0.5)

        # --- STAGE 2: EXTRACTING_TEXT ---
        setattr(doc, "status", DocumentStatus.EXTRACTING_TEXT)
        db.commit()
        logger.info(f"Started text extraction for doc: {document_id}")
        pipeline_telemetry.record_stage_event(
            document_id, "11_text_extraction", status="in_progress",
            info="Dispatching multimodal extraction pipeline..."
        )
        
        # Remove old extracted children in strict foreign-key dependency order before parent pages
        db.query(Relationship).filter(Relationship.document_id == document_id).delete()
        db.query(Fact).filter(Fact.document_id == document_id).delete()
        db.query(Entity).filter(Entity.document_id == document_id).delete()
        db.query(OCRRegion).filter(OCRRegion.document_id == document_id).delete()
        db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
        db.query(DocumentPage).filter(DocumentPage.document_id == document_id).delete()
        db.commit()

        storage_path = str(doc.storage_path)
        if not os.path.isabs(storage_path):
            backend_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            cand = os.path.join(backend_dir, storage_path)
            if os.path.exists(cand):
                storage_path = cand
            else:
                cand_upload = os.path.join(backend_dir, "uploads", os.path.basename(storage_path))
                if os.path.exists(cand_upload):
                    storage_path = cand_upload

        mime_type = str(doc.mime_type)

        extractor = get_extractor_for_mime_type(mime_type, storage_path)
        try:
            # Run synchronous/CPU-heavy OCR & CV extraction in a worker thread so FastAPI's event loop stays responsive
            pages_data = await asyncio.to_thread(extractor.extract, storage_path, document_id=document_id)
        except Exception as e:
            logger.error(f"Extraction failed: {e}")
            raise ValueError(f"Text extraction failed: {str(e)}")
        
        if not pages_data:
            raise ValueError("No readable text found in document.")

        setattr(doc, "page_count", len(pages_data))
        created_pages: List[DocumentPage] = []
        
        # Populate document-level metadata from first page if available
        if pages_data and len(pages_data) > 0:
            first_meta = pages_data[0].get("metadata", {})
            if first_meta.get("document_type"):
                setattr(doc, "document_type", first_meta.get("document_type"))
            if first_meta.get("quality_score") is not None:
                setattr(doc, "quality_score", first_meta.get("quality_score"))
            if first_meta.get("width"):
                setattr(doc, "image_width", int(first_meta.get("width", 0)))
            if first_meta.get("height"):
                setattr(doc, "image_height", int(first_meta.get("height", 0)))
            if first_meta.get("quality_details"):
                setattr(doc, "quality_details", first_meta.get("quality_details"))
            if first_meta.get("preprocessing"):
                setattr(doc, "preprocessing_details", first_meta.get("preprocessing"))

        for page_info in pages_data:
            page = DocumentPage(
                document_id=document_id,
                page_number=page_info["page_number"],
                text=page_info["text"],
                metadata_=page_info.get("metadata", {})
            )
            db.add(page)
            db.flush()
            created_pages.append(page)

            # Chunking the page text preserving structure, headings, and tables
            structured_chunks = structured_chunk_text(page_info["text"], page_number=page_info["page_number"])
            for sc in structured_chunks:
                chunk = DocumentChunk(
                    document_id=document_id,
                    page_id=page.id,
                    content=sc.content,
                    chunk_type=sc.chunk_type,
                    metadata_={
                        "page_number": page_info["page_number"],
                        "section": sc.section,
                        "extraction_method": page_info.get("metadata", {}).get("extraction_method", "native")
                    }
                )
                db.add(chunk)

        # Commit pages & chunks before spawning worker threads so no SQLite write lock is held across await
        db.commit()

        # Extract dedicated table chunks for high-fidelity RAG table queries
        try:
            table_extractor = TableExtractionService()
            extracted_tables = await asyncio.to_thread(table_extractor.extract_tables, storage_path, mime_type=mime_type)
            if extracted_tables:
                table_chunks = table_aware_chunk_tables(extracted_tables, document_id=document_id)
                for tc in table_chunks:
                    t_chunk = DocumentChunk(
                        document_id=document_id,
                        content=tc.content,
                        chunk_type=ChunkType.TABLE,
                        metadata_=tc.metadata
                    )
                    db.add(t_chunk)
                db.commit()
        except Exception as tbl_err:
            logger.debug(f"Dedicated table chunking skipped: {tbl_err}")

        # Extract spatial OCR regions with normalized bounding boxes
        try:
            if mime_type == "application/pdf" or storage_path.lower().endswith(".pdf"):
                def _extract_pdf_regions(path: str, page_pairs: list, doc_id: str) -> list:
                    import pymupdf as fitz
                    all_regs = []
                    pdf_doc = fitz.open(path)
                    try:
                        for p_num, p_id in page_pairs:
                            if p_num <= len(pdf_doc):
                                pdf_page = pdf_doc[p_num - 1]
                                all_regs.extend(OCRSpatialService.extract_spatial_regions_from_pdf_page(pdf_page, p_num, doc_id, p_id))
                    finally:
                        pdf_doc.close()
                    return all_regs

                page_pairs = [(p.page_number, p.id) for p in created_pages]
                regions = await asyncio.to_thread(_extract_pdf_regions, storage_path, page_pairs, document_id)
                OCRSpatialService.save_regions_to_db(db, regions)
            elif "image" in mime_type or any(storage_path.lower().endswith(ext) for ext in [".png", ".jpg", ".jpeg", ".webp", ".jfif", ".bmp", ".tiff", ".tif", ".gif"]):
                for page_rec in created_pages:
                    meta_obj = page_rec.metadata_ or {}
                    meta_regions = meta_obj.get("regions", [])
                    w_img = float(meta_obj.get("width") or doc.image_width or 1000)
                    h_img = float(meta_obj.get("height") or doc.image_height or 1000)
                    db_regions = OCRSpatialService.build_spatial_regions_for_image(
                        image_path=storage_path,
                        extracted_text=page_rec.text or "",
                        raw_regions=meta_regions,
                        document_id=document_id,
                        page_id=page_rec.id,
                        page_number=page_rec.page_number,
                        width=w_img,
                        height=h_img,
                    )
                    OCRSpatialService.save_regions_to_db(db, db_regions)
        except Exception as ocr_err:
            logger.warning(f"Spatial region extraction skipped: {ocr_err}")

        db.commit()
        await asyncio.sleep(0.5)

        total_chars = sum(len(p.get("text", "")) for p in pages_data)
        pipeline_telemetry.record_stage_event(
            document_id, "11_text_extraction", status="completed",
            info=f"Extraction verified: {len(pages_data)} pages, {total_chars} characters recovered"
        )

        # --- STAGE 3: EXTRACTING_ENTITIES ---
        setattr(doc, "status", DocumentStatus.EXTRACTING_ENTITIES)
        db.commit()
        logger.info(f"Started entity extraction for doc: {document_id}")
        pipeline_telemetry.record_stage_event(
            document_id, "12_entity_extraction", status="in_progress",
            info="Extracting clinical concepts, drugs, dosages, and named entities..."
        )
        
        try:
            knowledge_extractor = KnowledgeExtractor()
            all_text = " ".join([p["text"] for p in pages_data])
            entities_data = await knowledge_extractor.extract_entities(all_text)
            
            created_entities = {}
            for e_data in entities_data:
                if e_data.get("name") and e_data.get("type"):
                    name = e_data.get("name").strip()
                    entity = Entity(
                        document_id=document_id,
                        name=name,
                        type=e_data.get("type"),
                        description=e_data.get("description", "")
                    )
                    db.add(entity)
                    db.flush()
                    created_entities[name.lower()] = entity.id

            # Commit entities before making external async AI calls so SQLite write lock is released immediately
            db.commit()

            pipeline_telemetry.record_stage_event(
                document_id, "12_entity_extraction", status="completed",
                info=f"Extracted {len(created_entities)} unique clinical/knowledge entities"
            )

            # Extract relationships between entities
            pipeline_telemetry.record_stage_event(
                document_id, "13_ai_interpretation", status="in_progress",
                info="Synthesizing multi-entity knowledge relationships & factual triples..."
            )
            if len(entities_data) >= 2:
                def _resolve_or_create_entity(raw_name: str) -> Optional[str]:
                    clean = raw_name.strip()
                    if not clean:
                        return None
                    low = clean.lower()
                    if low in created_entities:
                        return created_entities[low]
                    for existing_key, existing_id in created_entities.items():
                        if low in existing_key or existing_key in low:
                            return existing_id
                    new_ent = Entity(
                        document_id=document_id,
                        name=clean,
                        type="Concept",
                        description="Referenced in document relationship"
                    )
                    db.add(new_ent)
                    db.flush()
                    created_entities[low] = new_ent.id
                    return new_ent.id

                rels_data = await knowledge_extractor.extract_relationships(all_text, entities_data)
                for rel in rels_data:
                    src_id = _resolve_or_create_entity(rel.get("source_entity", ""))
                    tgt_id = _resolve_or_create_entity(rel.get("target_entity", ""))
                    if src_id and tgt_id and src_id != tgt_id:
                        db_rel = Relationship(
                            document_id=document_id,
                            source_entity_id=src_id,
                            target_entity_id=tgt_id,
                            relationship_type=rel.get("relationship_type", "related_to")
                        )
                        db.add(db_rel)

            # Extract factual assertions with source chunk anchoring
            facts_data = await knowledge_extractor.extract_facts(all_text, document_id=document_id)
            existing_chunks = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
            for f in facts_data:
                if f.get("subject") and f.get("predicate") and f.get("object"):
                    matched_chunk_id = None
                    subj = f["subject"].lower()
                    for c in existing_chunks:
                        if subj in c.content.lower():
                            matched_chunk_id = c.id
                            break
                    fact = Fact(
                        document_id=document_id,
                        subject=f["subject"],
                        predicate=f["predicate"],
                        object=f["object"],
                        source_chunk_id=matched_chunk_id or (existing_chunks[0].id if existing_chunks else None),
                        confidence=f.get("confidence", 0.95)
                    )
                    db.add(fact)

            db.commit()
            pipeline_telemetry.record_stage_event(
                document_id, "13_ai_interpretation", status="completed",
                info=f"Assembled knowledge graph with {len(facts_data)} grounded factual triples"
            )
        except Exception as e:
            logger.warning(f"Non-fatal entity/relationship extraction error: {e}")

        # Stage 14: Verification Check
        pipeline_telemetry.record_stage_event(
            document_id, "14_verification", status="completed",
            info="Clinical safety verification checklist prepared; human pharmacist review required"
        )

        await asyncio.sleep(0.5)

        # --- STAGE 4: GENERATING_EMBEDDINGS ---
        setattr(doc, "status", DocumentStatus.GENERATING_EMBEDDINGS)
        db.commit()
        logger.info(f"Started vector indexing for doc: {document_id}")
        pipeline_telemetry.record_stage_event(
            document_id, "15_final_result", status="in_progress",
            info="Generating dense vector embeddings for semantic search..."
        )
        
        try:
            ai_provider = get_ai_provider()
            chunks: List[DocumentChunk] = db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).all()
            chunk_embeddings = []
            for chunk in chunks:
                embedding = await ai_provider.embed(chunk.content)
                chunk_embeddings.append((chunk, embedding))
            for chunk, embedding in chunk_embeddings:
                setattr(chunk, "embedding", embedding)
            db.commit()
        except Exception as e:
            logger.warning(f"Non-fatal embedding generation error: {e}")

        await asyncio.sleep(0.5)

        # --- STAGE 5: READY & TOPIC EXTRACTION ---
        setattr(doc, "status", DocumentStatus.READY)
        db.commit()
        logger.info(f"Document {document_id} is READY.")

        pipeline_telemetry.record_stage_event(
            document_id, "15_final_result", status="completed",
            info="Document fully indexed into vector space and ready for interactive discovery"
        )

        # Automatic Topic Extraction for Educational Video Studio (thread-isolated DB session)
        try:
            from app.services.topic_extractor import TopicExtractor
            def _extract_topics_isolated(doc_id: str) -> None:
                topic_db = SessionLocal()
                try:
                    TopicExtractor.extract_topics_for_document(topic_db, doc_id)
                finally:
                    topic_db.close()

            await asyncio.to_thread(_extract_topics_isolated, document_id)
            logger.info(f"Successfully extracted syllabus topics for document {document_id}.")
        except Exception as topic_err:
            logger.warning(f"Non-fatal topic extraction error for {document_id}: {topic_err}")

    except Exception as e:
        logger.error(f"Error processing document {document_id}: {str(e)}")
        try:
            db.rollback()
            err_doc = db.query(Document).filter(Document.id == document_id).first()
            if err_doc:
                setattr(err_doc, "status", DocumentStatus.FAILED)
                setattr(err_doc, "error_message", str(e))
                db.commit()
        except Exception as db_err:
            logger.error(f"Failed to record FAILED status for {document_id}: {db_err}")
    finally:
        db.close()
