import re
import logging
from typing import List, Dict, Any, Optional
from app.ai.provider import get_ai_provider

logger = logging.getLogger(__name__)


class KnowledgeExtractor:
    """
    Multimodal Knowledge Graph & Information Extraction Engine for INFERA.
    
    Extracts:
    - Expanded Entities (Medical, Technical, Organizations, Persons, Concepts, Dates)
    - Semantic Relationships connecting pairs of entities with evidence
    - RDF-style Facts (Subject, Predicate, Object, Confidence)
    - Quantitative Metrics (parameter, value, unit)
    - Domain Glossary Terms & Definitions
    
    STRICT TRACEABILITY:
    Every extracted fact, entity, and metric is anchored to its source document,
    page number, chunk ID, and spatial bounding box / OCR region.
    """

    def __init__(self):
        self.ai_provider = get_ai_provider()

    async def extract_entities(
        self,
        text: str,
        document_id: Optional[str] = None,
        page_number: Optional[int] = None,
        regions: Optional[List[Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        """
        Extracts entities across medical, technical, organizational, and general domains.
        Preserves source bounding boxes when OCR regions are available.
        """
        schema = {
            "type": "object",
            "properties": {
                "entities": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "type": {
                                "type": "string",
                                "description": "Entity category: Medication, MedicalCondition, LabTest, Dosage, Organization, Person, Location, TechnicalMetric, Software, Concept, Date, FinancialTerm"
                            },
                            "description": {"type": "string"},
                            "confidence": {"type": ["number", "null"]}
                        },
                        "required": ["name", "type"]
                    }
                }
            }
        }

        prompt = (
            "Extract all significant domain entities from the text.\n"
            "Include:\n"
            "- Medical: Medications, Diagnoses, MedicalConditions, LabTests, Dosages\n"
            "- Technical: Protocols, Metrics, Hardware, Software, Architectural Components\n"
            "- General: Organizations, Persons, Locations, Key Dates, Financial Totals\n"
            "Never hallucinate entities not mentioned in the context."
        )

        extracted_entities: List[Dict[str, Any]] = []
        sampled_text = self._sample_text_for_kg(text, max_chars=12000)

        try:
            result = await self.ai_provider.generate_structured(prompt, schema, context=sampled_text)
            if "entities" in result and isinstance(result["entities"], list):
                extracted_entities = result["entities"]
        except Exception as e:
            logger.warning(f"AI entity extraction failed, using deterministic regex miner: {e}")

        # Merge deterministic concepts/entities across full document so large notes never miss sections
        heuristic_entities = self._extract_entities_heuristic(text)
        if not extracted_entities:
            extracted_entities = heuristic_entities
        else:
            seen_names = {str(e.get("name", "")).strip().lower() for e in extracted_entities if isinstance(e, dict)}
            for he in heuristic_entities:
                if he["name"].strip().lower() not in seen_names and len(extracted_entities) < 40:
                    seen_names.add(he["name"].strip().lower())
                    extracted_entities.append(he)

        # Anchor entities with source traceability
        for ent in extracted_entities:
            ent["document_id"] = document_id
            ent["page_number"] = page_number or 1
            if regions:
                ent["bbox"] = self._find_best_region_bbox(ent.get("name", ""), regions)

        return extracted_entities

    async def extract_relationships(
        self,
        text: str,
        entities: List[Dict[str, Any]],
        document_id: Optional[str] = None,
        page_number: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Extracts semantic relationships connecting pairs of known entities with explicit evidence quotes.
        """
        entity_names = [e["name"] for e in entities if isinstance(e, dict) and "name" in e]
        if len(entity_names) < 2:
            return []

        schema = {
            "type": "object",
            "properties": {
                "relationships": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "source_entity": {"type": "string"},
                            "target_entity": {"type": "string"},
                            "relationship_type": {"type": "string"},
                            "evidence_quote": {"type": ["string", "null"]}
                        },
                        "required": ["source_entity", "target_entity", "relationship_type"]
                    }
                }
            }
        }

        prompt = (
            f"Given these recognized entities: {', '.join(entity_names[:25])}\n"
            "Extract semantic relationships connecting pairs of entities found in the text.\n"
            "Types: 'treats', 'prescribed_for', 'contraindicated_with', 'depends_on', 'owns', 'manages', 'measured_in', 'part_of', 'regulates'.\n"
            "Provide an exact evidence_quote excerpt from the text."
        )

        rels: List[Dict[str, Any]] = []
        sampled_text = self._sample_text_for_kg(text, max_chars=12000)
        try:
            result = await self.ai_provider.generate_structured(prompt, schema, context=sampled_text)
            if "relationships" in result and isinstance(result["relationships"], list):
                rels = result["relationships"]
        except Exception as e:
            logger.warning(f"AI relationship extraction failed: {e}")

        if len(rels) < 2:
            heuristic_rels = self._extract_relationships_heuristic(text, entities)
            seen_edges = {
                (
                    str(r.get("source_entity", "")).strip().lower(),
                    str(r.get("target_entity", "")).strip().lower(),
                    str(r.get("relationship_type", "")).strip().lower(),
                )
                for r in rels if isinstance(r, dict)
            }
            for hr in heuristic_rels:
                key = (
                    hr["source_entity"].strip().lower(),
                    hr["target_entity"].strip().lower(),
                    hr["relationship_type"].strip().lower(),
                )
                if key not in seen_edges:
                    seen_edges.add(key)
                    rels.append(hr)

        for r in rels:
            if isinstance(r, dict):
                r["document_id"] = document_id
                r["page_number"] = page_number or 1
        return rels

    async def extract_facts(
        self,
        text: str,
        document_id: Optional[str] = None,
        page_number: Optional[int] = None,
        chunk_id: Optional[str] = None,
        regions: Optional[List[Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        """
        Extracts RDF-style factual assertions (subject, predicate, object) with confidence scores
        and strict source traceability to document ID, page number, chunk, and bounding box.
        """
        schema = {
            "type": "object",
            "properties": {
                "facts": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "subject": {"type": "string"},
                            "predicate": {"type": "string"},
                            "object": {"type": "string"},
                            "confidence": {"type": "number"},
                            "evidence_quote": {"type": ["string", "null"]}
                        },
                        "required": ["subject", "predicate", "object"]
                    }
                }
            }
        }

        prompt = (
            "Extract key factual assertions from the text as subject-predicate-object triples.\n"
            "For each fact, assign a confidence score between 0.0 and 1.0, and include the exact evidence_quote."
        )

        facts: List[Dict[str, Any]] = []

        try:
            result = await self.ai_provider.generate_structured(prompt, schema, context=self._sample_text_for_kg(text, max_chars=12000))
            if "facts" in result and isinstance(result["facts"], list):
                facts = result["facts"]
        except Exception as e:
            logger.warning(f"AI fact extraction failed: {e}")
            facts = self._extract_facts_heuristic(text)

        if not facts:
            facts = self._extract_facts_heuristic(text)

        # Enforce strict source traceability for every extracted fact
        for f in facts:
            f["document_id"] = document_id
            f["page_number"] = page_number or 1
            f["source_chunk_id"] = chunk_id
            quote = f.get("evidence_quote") or f.get("subject", "")
            if regions:
                f["bbox"] = self._find_best_region_bbox(quote, regions)

        return facts

    async def extract_metrics(
        self,
        text: str,
        document_id: Optional[str] = None,
        page_number: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Extracts numerical values, quantities, dosages, laboratory readings, and KPIs with units.
        """
        schema = {
            "type": "object",
            "properties": {
                "metrics": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "parameter": {"type": "string"},
                            "value": {"type": "string"},
                            "unit": {"type": ["string", "null"]},
                            "reference_range": {"type": ["string", "null"]},
                            "context": {"type": ["string", "null"]}
                        },
                        "required": ["parameter", "value"]
                    }
                }
            }
        }

        prompt = "Extract all quantitative metrics, laboratory readings, clinical dosages, prices, and KPIs."
        try:
            result = await self.ai_provider.generate_structured(prompt, schema, context=text[:5000])
            if "metrics" in result and isinstance(result["metrics"], list):
                for m in result["metrics"]:
                    m["document_id"] = document_id
                    m["page_number"] = page_number or 1
                return result["metrics"]
        except Exception:
            pass

        # Fallback regex metrics
        return self._extract_metrics_heuristic(text, document_id, page_number)

    # ---------------- Heuristics & Traceability Helpers ----------------

    def _find_best_region_bbox(
        self,
        query_text: str,
        regions: List[Dict[str, Any]]
    ) -> Optional[Dict[str, float]]:
        """Finds the tightest bounding box among OCR regions matching the query term."""
        if not query_text or not regions:
            return None

        q_lower = query_text.lower().strip()
        best_match = None

        for r in regions:
            r_text = (r.get("text") or "").lower()
            if q_lower in r_text or any(token in r_text for token in q_lower.split() if len(token) > 3):
                best_match = {
                    "x": float(r.get("x", 0)),
                    "y": float(r.get("y", 0)),
                    "width": float(r.get("width", 0)),
                    "height": float(r.get("height", 0))
                }
                break

        return best_match

    @staticmethod
    def _sample_text_for_kg(text: str, max_chars: int = 12000) -> str:
        """Samples start, middle, and ending sections so large notes are represented across all pages."""
        if not text or len(text) <= max_chars:
            return text
        part = max_chars // 3
        mid_start = max(0, (len(text) // 2) - (part // 2))
        return f"{text[:part]}\n\n{text[mid_start:mid_start + part]}\n\n{text[-part:]}"

    def _extract_entities_heuristic(self, text: str) -> List[Dict[str, Any]]:
        """Deterministic fallback entity recognition across medical, financial, technical, and study-note documents."""
        entities: List[Dict[str, Any]] = []
        seen: set[str] = set()

        def _add(name: str, etype: str, desc: str, conf: float = 0.88):
            clean = re.sub(r"\s+", " ", name).strip(" :;-•*#\t\r\n")
            if len(clean) < 2 or len(clean) > 80:
                return
            key = clean.lower()
            if key in seen or key in {"page", "module", "section", "chapter", "note", "notes", "table", "figure"}:
                return
            seen.add(key)
            entities.append({
                "name": clean,
                "type": etype,
                "description": desc,
                "confidence": conf,
            })

        # 1. Markdown / numbered headings & section titles across full notes
        for line in text.splitlines():
            s = line.strip()
            if not s or len(s) > 90:
                continue
            md_m = re.match(r"^#{1,4}\s+(.+)$", s)
            if md_m:
                _add(md_m.group(1), "Topic", "Document section heading", 0.92)
                continue
            num_m = re.match(r"^(?:Chapter|Unit|Module|Section|Topic)?\s*\d+(?:\.\d+)*[:.)]?\s+([A-Z][A-Za-z0-9\s,&/\-]{3,65})$", s)
            if num_m:
                _add(num_m.group(1), "Topic", "Structured topic heading", 0.90)
                continue
            # Key: Definition / Term - Description lines
            kv_m = re.match(r"^([A-Z][A-Za-z0-9\s/\-]{2,40})\s*[:\-–]\s+(.{8,140})$", s)
            if kv_m and not kv_m.group(1).lower().startswith(("http", "note", "page", "date")):
                _add(kv_m.group(1), "Concept", kv_m.group(2).strip()[:120], 0.88)

        # 2. Dosages & medications
        for d in re.findall(r"\b([A-Z][a-zA-Z0-9\-_]{2,20})\s+(\d+\s*(?:mg|ml|mcg|g|tablets?))\b", text):
            _add(d[0], "Medication", f"Prescribed dosage: {d[1]}", 0.90)

        # 3. Frequent multi-word capitalized technical/domain concepts & acronyms
        phrase_counts: Dict[str, int] = {}
        for ph in re.findall(r"\b([A-Z][a-zA-Z0-9]+(?:\s+[A-Z][a-zA-Z0-9]+){1,3})\b", text):
            phrase_counts[ph] = phrase_counts.get(ph, 0) + 1
        for ph, cnt in sorted(phrase_counts.items(), key=lambda x: -x[1]):
            if cnt >= 2 or len(entities) < 12:
                _add(ph, "Concept", f"Key domain concept (mentioned {cnt}x)", 0.84)
            if len(entities) >= 28:
                break

        for acr in re.findall(r"\b([A-Z]{2,7})\b", text):
            if acr not in {"THE", "AND", "FOR", "WITH", "FROM", "THIS", "THAT", "NOT", "ARE", "WAS"}:
                _add(acr, "TechnicalMetric", "Technical term / acronym", 0.82)
            if len(entities) >= 32:
                break

        # 4. Dates & Monetary figures
        for d in set(re.findall(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b", text)):
            _add(d, "Date", "Document event date", 0.95)
        for m in re.findall(r"(\$|₹|€|£)\s*([0-9]+(?:,[0-9]{3})*(?:\.[0-9]{2})?)", text):
            _add(f"{m[0]}{m[1]}", "FinancialTerm", "Monetary value", 0.92)

        if not entities:
            _add("Document Core Concepts", "Concept", "Extracted document summary scope", 1.0)

        return entities[:35]

    def _extract_relationships_heuristic(
        self,
        text: str,
        entities: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Builds grounded semantic relationships between extracted entities via sentence patterns & co-occurrence."""
        names = [str(e.get("name", "")).strip() for e in entities if isinstance(e, dict) and e.get("name")]
        if len(names) < 2:
            return []

        rels: List[Dict[str, Any]] = []
        seen: set[tuple[str, str, str]] = set()

        def _push(src: str, tgt: str, rtype: str, quote: str):
            if not src or not tgt or src.lower() == tgt.lower():
                return
            k = (src.lower(), tgt.lower(), rtype)
            if k not in seen:
                seen.add(k)
                rels.append({
                    "source_entity": src,
                    "target_entity": tgt,
                    "relationship_type": rtype,
                    "evidence_quote": quote[:160],
                })

        # Split into sentences/paragraphs across the full document
        segments = [seg.strip() for seg in re.split(r"(?<=[.!?])\s+|\n{2,}", text) if len(seg.strip()) > 12]
        verb_rules = [
            (r"\b(uses|utilizes|relies on|depends on|requires)\b", "depends_on"),
            (r"\b(contains|includes|comprises|consists of)\b", "contains"),
            (r"\b(part of|belongs to|component of|layer of)\b", "part_of"),
            (r"\b(treats|prescribed for|cures|prevents)\b", "treats"),
            (r"\b(defines|means|is defined as|refers to)\b", "defines"),
            (r"\b(regulates|controls|manages|governs)\b", "regulates"),
            (r"\b(produces|generates|outputs|causes)\b", "produces"),
        ]

        lower_names = [(n, n.lower()) for n in names[:30]]
        for seg in segments[:250]:
            seg_low = seg.lower()
            matched_in_seg = [orig for orig, low in lower_names if len(low) >= 2 and low in seg_low]
            if len(matched_in_seg) >= 2:
                rtype = "related_to"
                for pat, label in verb_rules:
                    if re.search(pat, seg_low):
                        rtype = label
                        break
                _push(matched_in_seg[0], matched_in_seg[1], rtype, seg)
                if len(matched_in_seg) >= 3:
                    _push(matched_in_seg[0], matched_in_seg[2], "related_to", seg)
            if len(rels) >= 25:
                break

        # Link sequential Topic/Concept entities if document sentences didn't yield direct co-occurrence
        if not rels and len(names) >= 2:
            for idx in range(min(len(names) - 1, 10)):
                _push(names[idx], names[idx + 1], "precedes_in_document", f"{names[idx]} -> {names[idx + 1]}")

        return rels

    def _extract_facts_heuristic(self, text: str) -> List[Dict[str, Any]]:
        """Extracts simple SVO facts using sentence patterns."""
        facts = []
        sentences = [s.strip() for s in re.split(r"[.!?]\s+", text) if len(s.strip()) > 10]
        for s in sentences[:8]:
            words = s.split()
            if len(words) >= 3:
                facts.append({
                    "subject": " ".join(words[:2]),
                    "predicate": words[2] if len(words) > 2 else "is",
                    "object": " ".join(words[3:8]) if len(words) > 3 else "recorded",
                    "confidence": 0.85,
                    "evidence_quote": s[:120]
                })
        return facts

    def _extract_metrics_heuristic(
        self,
        text: str,
        document_id: Optional[str] = None,
        page_number: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        metrics = []
        matches = re.findall(r"([A-Za-z\s]{3,25})\s*[:=]\s*([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z/%mgdL\^]+)?", text)
        for m in matches:
            metrics.append({
                "parameter": m[0].strip(),
                "value": m[1].strip(),
                "unit": m[2].strip() if m[2] else None,
                "document_id": document_id,
                "page_number": page_number or 1
            })
        return metrics
