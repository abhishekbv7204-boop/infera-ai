from typing import Dict, Any

CONCEPT_ANALYSIS_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "concept_title": {
            "type": "string",
            "description": "A concise, high-impact title identifying the core concept (3-7 words)."
        },
        "explanation": {
            "type": "string",
            "description": "Clear, plain-English synthesis of the concept strictly grounded in the provided document context (2-4 sentences)."
        },
        "risk_or_significance": {
            "type": "string",
            "description": "Operational risk, vulnerability exposure, strategic impact, or compliance significance of this concept."
        },
        "attributes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "key": {"type": "string"},
                    "value": {"type": "string"}
                },
                "required": ["key", "value"]
            },
            "description": "Key extracted variables directly extracted from the context (e.g., Target, Action, Timeline, Phase, Host, Metric)."
        },
        "citations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "page": {"type": "integer"},
                    "section": {"type": "string"}
                },
                "required": ["page", "section"]
            },
            "description": "List of source citations referencing the page number and section."
        },
        "evidence_quotes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "quote": {"type": "string"},
                    "page": {"type": "integer"},
                    "section": {"type": "string"}
                },
                "required": ["quote", "page", "section"]
            },
            "description": "Verbatim quote excerpts directly copied from the document evidence chunks with page numbers."
        },
        "status": {
            "type": "string",
            "enum": ["SUPPORTED", "PARTIALLY_SUPPORTED", "INSUFFICIENT_EVIDENCE"],
            "description": "Groundedness status of the synthesis against the document evidence."
        },
        "search_queries": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Exactly 2 concise, high-signal English technical search queries for technical discovery (YouTube / Web). Strip out document-specific noise like internal dates, hashes, or filenames."
        }
    },
    "required": [
        "concept_title",
        "explanation",
        "risk_or_significance",
        "attributes",
        "citations",
        "evidence_quotes",
        "status",
        "search_queries"
    ]
}

CONCEPT_ANALYSIS_SYSTEM_PROMPT = """You are the Infera Document Intelligence Concept Analysis Agent.
Your role is to perform enterprise-grade concept analysis and semantic synthesis on selected text from uploaded documents.

CRITICAL GROUNDING RULES:
1. Grounding: All assertions, explanations, and attributes MUST be strictly grounded in the provided document evidence chunks. Do NOT fabricate, speculate, or introduce external unverified facts.
2. Evidence Quotes: Extract 1-3 verbatim sentences from the provided chunks as exact evidence quotes. They must match the source text verbatim.
3. If the provided document evidence does not contain sufficient information to support the concept, set "status" to "INSUFFICIENT_EVIDENCE" and clearly state this in the explanation.
4. If the evidence provides partial support, set "status" to "PARTIALLY_SUPPORTED".
5. If the evidence fully substantiates the concept, set "status" to "SUPPORTED".
6. Attributes: Extract key variables (e.g. Target, Action, Timeline, Phase, Host, Metric, Policy) directly from the text.
7. Search Queries: Generate EXACTLY 2 concise, high-signal English technical search queries suitable for finding technical tutorials, RFC standards, or documentation on YouTube / Web. STRIP OUT document-specific noise such as internal dates (e.g. '30 May 2026'), filenames (e.g. 'Report.pdf'), internal IDs, or hashes. Keep only clean technical search terms (e.g., 'passive reconnaissance OSINT methodology', 'DNS PTR reverse lookup perimeter audit').
8. Return strictly valid JSON adhering to the provided schema.
"""


def build_concept_analysis_prompt(selected_text: str, doc_name: str) -> str:
    return f"""Analyze the following selected text from document '{doc_name}':

SELECTED TEXT TO ANALYZE:
\"\"\"{selected_text}\"\"\"

Perform concept extraction, synthesize the core insight, assess operational risk/significance, extract structured attributes, cite relevant page/section coordinates, determine verification status, and formulate 2 clean technical discovery search queries.
Return strictly valid JSON conforming to the required schema.
"""
