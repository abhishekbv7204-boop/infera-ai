import re
import uuid
import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

from app.services.document_parser import UniversalDocumentParser, ParsedDocument
from app.services.table_extraction_service import TableExtractionService
from app.services.structured_extraction_service import StructuredExtractionService
from app.knowledge.extractor import KnowledgeExtractor
from app.ai.provider import get_ai_provider

logger = logging.getLogger(__name__)


class UniversalAnalysisReport(BaseModel):
    report_id: str
    document_id: Optional[str] = None
    document_name: str
    document_classification: str
    summary: str
    important_information: List[str] = Field(default_factory=list)
    key_findings: List[str] = Field(default_factory=list)
    important_dates: List[Dict[str, str]] = Field(default_factory=list)
    entities: List[Dict[str, Any]] = Field(default_factory=list)
    tables: List[Dict[str, Any]] = Field(default_factory=list)
    action_items: List[str] = Field(default_factory=list)
    warnings: List[Dict[str, str]] = Field(default_factory=list)
    structured_output: Dict[str, Any] = Field(default_factory=dict)
    source_citations: List[Dict[str, Any]] = Field(default_factory=list)
    verification_status: str = "pending_review"

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


class UniversalDocumentAnalysisService:
    """
    Universal Document Analysis Engine for INFERA.
    
    Generates:
    - Executive Document Summary
    - Important Information & Disclaimers
    - Key Findings & Insights
    - Important Dates & Milestones
    - Domain Entities
    - Structured Tables
    - Action Items
    - Critical Warnings & Risks
    - Tailored Structured JSON Output
    
    Adapts domain logic according to document classification:
    - Medical Prescriptions & Diagnostic Reports
    - Invoices & Financial Receipts
    - Handwritten Notes & Meeting Summaries
    - Technical Specifications & Research Documents
    """

    def __init__(self):
        self.ai_provider = get_ai_provider()
        self.parser = UniversalDocumentParser()
        self.table_service = TableExtractionService()
        self.structured_service = StructuredExtractionService()
        self.knowledge_extractor = KnowledgeExtractor()

    async def analyze_document(
        self,
        document_text: str,
        document_id: Optional[str] = None,
        document_name: str = "Document",
        document_classification: str = "printed_document",
        file_path: Optional[str] = None,
        page_number: int = 1
    ) -> UniversalAnalysisReport:
        """
        Executes end-to-end universal document analysis adapting to document type.
        """
        report_id = f"ana_{uuid.uuid4().hex[:8]}"

        # 1. Extract structured tables
        extracted_tables = []
        if file_path:
            raw_tables = self.table_service.extract_tables(file_path)
            extracted_tables = [t.to_dict() for t in raw_tables]
        else:
            raw_tables = self.table_service.extract_tables_from_text(document_text, page_number=page_number)
            extracted_tables = [t.to_dict() for t in raw_tables]

        # 2. Extract domain entities and metrics
        entities = await self.knowledge_extractor.extract_entities(
            text=document_text,
            document_id=document_id,
            page_number=page_number
        )

        metrics = await self.knowledge_extractor.extract_metrics(
            text=document_text,
            document_id=document_id,
            page_number=page_number
        )

        # 3. Extract domain-specific structured output
        structured_output = await self.structured_service.auto_extract(
            text=document_text,
            document_type=document_classification,
            document_name=document_name
        )
        if not isinstance(structured_output, dict):
            structured_output = {}
        if metrics and not structured_output.get("metrics_and_numbers"):
            structured_output["metrics_and_numbers"] = [
                {
                    "label": m.get("parameter", "Metric"),
                    "value": f"{m.get('value', '')} {m.get('unit') or ''}".strip(),
                }
                for m in metrics[:10]
            ]
        # Strip pure null noise keys while retaining non-empty structured fields/arrays
        structured_output = {
            k: v for k, v in structured_output.items()
            if v is not None and v != [] and v != {}
        }

        # 4. Generate AI summary, key findings, action items, and warnings
        schema = {
            "type": "object",
            "properties": {
                "summary": {"type": "string", "description": "Concise executive overview of the document"},
                "important_information": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Crucial notices, policies, patient/client identifiers, or terms"
                },
                "key_findings": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Core empirical facts, diagnostics, or financial totals"
                },
                "important_dates": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "date": {"type": "string"},
                            "context": {"type": "string"}
                        },
                        "required": ["date", "context"]
                    }
                },
                "action_items": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Required follow-ups, pending tasks, or medication instructions"
                },
                "warnings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "level": {"type": "string", "description": "CRITICAL, HIGH, MEDIUM, LOW"},
                            "warning": {"type": "string"},
                            "source_reference": {"type": "string"}
                        },
                        "required": ["level", "warning"]
                    }
                }
            },
            "required": ["summary", "key_findings", "action_items"]
        }

        prompt = (
            f"You are a Universal Document Intelligence Engine.\n"
            f"Analyze the following {document_classification.upper().replace('_', ' ')}:\n"
            f"Document Title: {document_name}\n\n"
            f"Strict requirements:\n"
            f"1. Summarize clearly and accurately.\n"
            f"2. Extract explicit key findings, important dates, and required action items.\n"
            f"3. Highlight warnings (e.g. medical risks, contraindications, payment deadlines, compliance hazards).\n"
            f"4. Ground every finding strictly in the provided text; do not extrapolate or hallucinate."
        )

        ai_analysis = {}
        sampled_context = self._build_long_document_context(document_text, max_chars=12000)
        try:
            ai_analysis = await self.ai_provider.generate_structured(
                prompt=prompt,
                schema=schema,
                context=sampled_context
            )
        except Exception as e:
            logger.warning(f"Universal analysis AI call fallback: {e}")

        # Fallback heuristic population if AI returns empty or offline
        summary = ai_analysis.get("summary") or self._heuristic_summary(document_text, document_classification)
        important_info = ai_analysis.get("important_information") or self._heuristic_important_info(document_text)
        key_findings = ai_analysis.get("key_findings") or self._heuristic_key_findings(document_text, document_classification)
        important_dates = ai_analysis.get("important_dates") or self._heuristic_dates(document_text)
        action_items = ai_analysis.get("action_items") or self._heuristic_action_items(document_text, document_classification)
        warnings = ai_analysis.get("warnings") or self._heuristic_warnings(document_text, document_classification)

        # Source citations
        citations = []
        for idx, kf in enumerate(key_findings[:5]):
            citations.append({
                "citation_id": f"cit_{idx + 1}",
                "document_id": document_id,
                "page_number": page_number,
                "statement": kf,
                "source_type": "direct_text_extraction"
            })

        return UniversalAnalysisReport(
            report_id=report_id,
            document_id=document_id,
            document_name=document_name,
            document_classification=document_classification,
            summary=summary,
            important_information=important_info,
            key_findings=key_findings,
            important_dates=important_dates,
            entities=entities,
            tables=extracted_tables,
            action_items=action_items,
            warnings=warnings,
            structured_output=structured_output,
            source_citations=citations
        )

    # ---------------- Heuristic Fallback Helpers ----------------

    @staticmethod
    def _build_long_document_context(text: str, max_chars: int = 12000) -> str:
        """Builds representative coverage across long documents (start, middle sections, and end)."""
        if not text or len(text) <= max_chars:
            return text
        part = max_chars // 3
        mid_start = max(0, (len(text) // 2) - (part // 2))
        return (
            f"{text[:part]}\n\n"
            f"... [Middle Section Excerpt] ...\n"
            f"{text[mid_start:mid_start + part]}\n\n"
            f"... [Ending Section Excerpt] ...\n"
            f"{text[-part:]}"
        )

    def _heuristic_summary(self, text: str, doc_type: str) -> str:
        paras = [p.strip() for p in text.split("\n\n") if len(p.strip()) > 30]
        if paras:
            return f"Document of type '{doc_type.replace('_', ' ').title()}'. Overview: {paras[0][:250]}..."
        return f"Structured document analyzed as {doc_type.replace('_', ' ').title()}."

    def _heuristic_important_info(self, text: str) -> List[str]:
        info = []
        for line in text.split("\n"):
            s = line.strip()
            if any(k in s.lower() for k in ("patient", "invoice #", "due date", "dr.", "total:", "warning:", "notice:")):
                info.append(s[:120])
        return info[:6]

    def _heuristic_key_findings(self, text: str, doc_type: str) -> List[str]:
        findings = []
        for line in text.split("\n"):
            s = line.strip()
            if re.search(r"(\$|₹|€|£)\s*\d+|\b\d+\s*(?:mg|ml|%)\b|diagnosed|concluded|result:", s, re.IGNORECASE):
                findings.append(s[:100])
        if not findings:
            for line in text.split("\n"):
                s = line.strip()
                if len(s) > 20 and "adobestock" not in s.lower():
                    findings.append(s[:140])
        return findings[:6] if findings else ["Extracted document text and metadata indexed; see Structured Output sections for full breakdown."]

    def _heuristic_dates(self, text: str) -> List[Dict[str, str]]:
        dates = []
        matches = re.finditer(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b", text)
        for m in matches:
            dates.append({
                "date": m.group(1),
                "context": text[max(0, m.start() - 25):min(len(text), m.end() + 25)].strip()
            })
        return dates[:5]

    def _heuristic_action_items(self, text: str, doc_type: str) -> List[str]:
        actions = []
        if "prescription" in doc_type.lower():
            actions.append("Pharmacist verification required prior to dispensing medication.")
            actions.append("Follow prescribed dosage, frequency, and duration instructions strictly.")
        elif "invoice" in doc_type.lower():
            actions.append("Verify invoice line items and remit payment before the stated due date.")
        else:
            actions.append("Review extracted findings and archive in workspace knowledge base.")
        return actions

    def _heuristic_warnings(self, text: str, doc_type: str) -> List[Dict[str, str]]:
        warnings = []
        if "prescription" in doc_type.lower():
            warnings.append({
                "level": "CRITICAL",
                "warning": "Qualified medical professional or pharmacist sign-off mandated before medication dispensing.",
                "source_reference": "Clinical Protocol"
            })
        if any(term in text.lower() for term in ("overdue", "contraindicated", "allergy", "penalties", "warning", "caution")):
            warnings.append({
                "level": "HIGH",
                "warning": "Explicit caution or advisory keyword detected in document text.",
                "source_reference": "Document Text"
            })
        return warnings
