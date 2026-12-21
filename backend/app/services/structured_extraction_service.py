import json
import logging
from typing import Dict, Any, Optional, List
from pydantic import BaseModel, Field

from app.ai.provider import get_ai_provider

logger = logging.getLogger(__name__)


PRESET_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "invoice": {
        "title": "InvoiceSchema",
        "type": "object",
        "properties": {
            "invoice_number": {"type": ["string", "null"], "description": "The explicit invoice or bill number."},
            "date": {"type": ["string", "null"], "description": "Invoice issuance date."},
            "due_date": {"type": ["string", "null"], "description": "Payment due date if specified."},
            "vendor": {
                "type": "object",
                "properties": {
                    "name": {"type": ["string", "null"]},
                    "address": {"type": ["string", "null"]},
                    "phone": {"type": ["string", "null"]},
                    "tax_id": {"type": ["string", "null"]}
                }
            },
            "customer": {
                "type": "object",
                "properties": {
                    "name": {"type": ["string", "null"]},
                    "address": {"type": ["string", "null"]}
                }
            },
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "description": {"type": "string"},
                        "quantity": {"type": ["number", "null"]},
                        "unit_price": {"type": ["number", "null"]},
                        "total_price": {"type": ["number", "null"]}
                    },
                    "required": ["description"]
                }
            },
            "subtotal": {"type": ["number", "null"]},
            "tax": {"type": ["number", "null"]},
            "total": {"type": ["number", "null"], "description": "Final total payable amount."},
            "currency": {"type": ["string", "null"], "description": "Currency symbol or ISO code e.g. USD, EUR, INR."}
        },
        "required": ["items"]
    },

    "medical_prescription": {
        "title": "MedicalPrescriptionSchema",
        "type": "object",
        "properties": {
            "patient_name": {"type": ["string", "null"]},
            "patient_age": {"type": ["string", "null"]},
            "doctor_name": {"type": ["string", "null"]},
            "clinic_or_hospital": {"type": ["string", "null"]},
            "date": {"type": ["string", "null"]},
            "diagnosis": {"type": ["string", "null"], "description": "Diagnosed illness or primary symptoms."},
            "medications": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string", "description": "Brand or generic drug name."},
                        "dosage": {"type": ["string", "null"], "description": "Strength e.g. 500mg, 10ml."},
                        "frequency": {"type": ["string", "null"], "description": "e.g. Once daily, TID, BID."},
                        "duration": {"type": ["string", "null"], "description": "e.g. 5 days, 1 month."},
                        "instructions": {"type": ["string", "null"], "description": "e.g. After meals, with water."}
                    },
                    "required": ["name"]
                }
            },
            "clinical_advice": {"type": ["string", "null"], "description": "Non-pharmaceutical recommendations or dietary advice."}
        },
        "required": ["medications"]
    },

    "medical_report": {
        "title": "MedicalReportSchema",
        "type": "object",
        "properties": {
            "patient_name": {"type": ["string", "null"]},
            "patient_id": {"type": ["string", "null"]},
            "date": {"type": ["string", "null"]},
            "laboratory_or_hospital": {"type": ["string", "null"]},
            "referring_physician": {"type": ["string", "null"]},
            "test_name": {"type": ["string", "null"], "description": "e.g. Complete Blood Count, Lipid Panel, MRI."},
            "test_results": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "parameter": {"type": "string", "description": "Analyte or parameter name e.g. Hemoglobin, Glucose."},
                        "value": {"type": "string", "description": "Observed test reading."},
                        "unit": {"type": ["string", "null"], "description": "Unit of measurement e.g. mg/dL, g/L."},
                        "reference_range": {"type": ["string", "null"], "description": "Normal biological reference interval."},
                        "status": {"type": ["string", "null"], "description": "NORMAL, HIGH, LOW, or ABNORMAL."}
                    },
                    "required": ["parameter", "value"]
                }
            },
            "clinical_impression": {"type": ["string", "null"], "description": "Pathologist or radiologist conclusion."}
        },
        "required": ["test_results"]
    },

    "handwritten_notes": {
        "title": "HandwrittenNotesSchema",
        "type": "object",
        "properties": {
            "title": {"type": ["string", "null"]},
            "date": {"type": ["string", "null"]},
            "headings": {
                "type": "array",
                "items": {"type": "string"}
            },
            "paragraphs": {
                "type": "array",
                "items": {"type": "string"}
            },
            "important_points": {
                "type": "array",
                "items": {"type": "string"},
                "description": "Key takeaways, definitions, or highlighted points."
            },
            "lists": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "list_title": {"type": ["string", "null"]},
                        "items": {"type": "array", "items": {"type": "string"}}
                    },
                    "required": ["items"]
                }
            },
            "summary": {"type": ["string", "null"]}
        },
        "required": ["important_points"]
    },

    "receipt": {
        "title": "ReceiptSchema",
        "type": "object",
        "properties": {
            "store_name": {"type": ["string", "null"]},
            "date": {"type": ["string", "null"]},
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "item_name": {"type": "string"},
                        "price": {"type": ["number", "null"]}
                    },
                    "required": ["item_name"]
                }
            },
            "subtotal": {"type": ["number", "null"]},
            "tax": {"type": ["number", "null"]},
            "total": {"type": ["number", "null"]},
            "payment_method": {"type": ["string", "null"]}
        },
        "required": ["items"]
    },

    "universal_structured": {
        "title": "UniversalStructuredSchema",
        "type": "object",
        "properties": {
            "document_title": {"type": ["string", "null"]},
            "document_purpose": {"type": ["string", "null"]},
            "key_value_fields": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string"},
                        "value": {"type": "string"}
                    },
                    "required": ["label", "value"]
                }
            },
            "sections": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "heading": {"type": "string"},
                        "key_points": {"type": "array", "items": {"type": "string"}}
                    },
                    "required": ["heading"]
                }
            },
            "metrics_and_numbers": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "label": {"type": "string"},
                        "value": {"type": "string"}
                    },
                    "required": ["label", "value"]
                }
            },
            "key_takeaways": {
                "type": "array",
                "items": {"type": "string"}
            }
        },
        "required": ["sections", "key_takeaways"]
    }
}


class StructuredExtractionService:
    """
    Schema-Based Structured Information Extraction Engine for INFERA.
    
    Transforms raw or OCR-extracted document content into schema-compliant JSON representations.
    Supports predefined schemas (invoice, medical prescription, medical report, notebook, receipt)
    and arbitrary user-supplied JSON schemas.
    
    STRICT ZERO-HALLUCINATION POLICY:
    Never synthesizes or guesses missing values. Unmentioned fields are left as null.
    """

    def __init__(self):
        self.ai_provider = get_ai_provider()

    @staticmethod
    def get_available_presets() -> List[str]:
        return list(PRESET_SCHEMAS.keys())

    @staticmethod
    def get_preset_schema(name: str) -> Optional[Dict[str, Any]]:
        return PRESET_SCHEMAS.get(name)

    async def extract_with_preset_schema(
        self,
        text: str,
        preset_name: str,
        document_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Extracts information using one of the certified preset schemas."""
        schema = PRESET_SCHEMAS.get(preset_name)
        if not schema:
            raise ValueError(f"Unknown preset schema '{preset_name}'. Available: {list(PRESET_SCHEMAS.keys())}")

        return await self.extract_with_custom_schema(
            text=text,
            schema=schema,
            document_name=document_name,
            schema_name=preset_name
        )

    async def extract_with_custom_schema(
        self,
        text: str,
        schema: Dict[str, Any],
        document_name: Optional[str] = None,
        schema_name: Optional[str] = "custom_schema"
    ) -> Dict[str, Any]:
        """
        Extracts structured fields matching an arbitrary JSON schema.
        Enforces zero hallucination.
        """
        if not text or not text.strip():
            return {}

        prompt = (
            f"You are a strict, high-fidelity document information extraction engine.\n"
            f"Document: {document_name or 'Uploaded Document'}\n"
            f"Target Schema: {schema_name}\n\n"
            f"CRITICAL EXTRACTION RULES:\n"
            f"1. DO NOT GENERATE OR GUESS MISSING VALUES. If a field is not explicitly present in the text, return null or omit it.\n"
            f"2. Never hallucinate names, numbers, prices, dates, or dosages.\n"
            f"3. Preserve exact textual strings for medications, parameters, and entities.\n"
            f"4. Conform strictly to the types defined in the JSON Schema.\n"
        )

        truncated_context = text[:25000] if len(text) > 25000 else text

        try:
            result = await self.ai_provider.generate_structured(
                prompt=prompt,
                schema=schema,
                context=truncated_context
            )
            # Check if result is simulated dummy data or empty
            required_keys = schema.get("required", []) or list(schema.get("properties", {}).keys())[:2]
            is_empty_stub = not result or result == {"result": "simulated_structured_data"} or not any(k in result for k in required_keys)
            if not is_empty_stub:
                # If all values in result are empty lists or None, it's an empty model stub
                is_empty_stub = all(not v for v in result.values()) or (schema_name == "medical_prescription" and not result.get("medications"))
            
            if is_empty_stub:
                return self._heuristic_fallback_extraction(text, schema_name or "generic")

            return self._sanitize_result(result)
        except Exception as e:
            logger.error(f"Structured extraction error with schema {schema_name}: {e}")
            # Fallback deterministic pattern extraction
            return self._heuristic_fallback_extraction(text, schema_name or "generic")

    async def auto_extract(
        self,
        text: str,
        document_type: str,
        document_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Automatically selects the best preset schema based on classified document category.
        """
        mapping = {
            "invoice": "invoice",
            "receipt": "receipt",
            "medical_prescription": "medical_prescription",
            "prescription": "medical_prescription",
            "medical_report": "medical_report",
            "handwritten_notes": "handwritten_notes",
            "notebook": "handwritten_notes"
        }

        matched_preset = mapping.get(document_type.lower())
        if matched_preset:
            extracted = await self.extract_with_preset_schema(text, matched_preset, document_name)
            if isinstance(extracted, dict) and any(v for v in extracted.values()):
                return extracted

        # Rich universal structured schema for general notes, scans, articles, technical docs, or sparse reports
        return await self.extract_with_preset_schema(text, "universal_structured", document_name)

    def _sanitize_result(self, data: Any) -> Any:
        """Removes placeholder strings like 'N/A', 'Unknown', 'None' from extracted objects."""
        if isinstance(data, dict):
            cleaned = {}
            for k, v in data.items():
                if v in ("N/A", "unknown", "None", "null", "undefined", "[Not specified]"):
                    cleaned[k] = None
                else:
                    cleaned[k] = self._sanitize_result(v)
            return cleaned
        elif isinstance(data, list):
            return [self._sanitize_result(i) for i in data]
        return data

    def _heuristic_fallback_extraction(self, text: str, schema_name: str) -> Dict[str, Any]:
        """Deterministic heuristic extraction when AI provider is offline or unreachable."""
        import re
        if schema_name == "invoice":
            inv_match = re.search(r"invoice\s*#?:?\s*([A-Za-z0-9\-_]+)", text, re.IGNORECASE)
            total_match = re.search(r"total\s*[:$]?\s*([0-9]+(?:\.[0-9]{2})?)", text, re.IGNORECASE)
            date_match = re.search(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b", text)
            return {
                "invoice_number": inv_match.group(1) if inv_match else None,
                "date": date_match.group(1) if date_match else None,
                "vendor": {"name": None, "address": None, "phone": None},
                "items": [],
                "total": float(total_match.group(1)) if total_match else None
            }
        elif schema_name == "medical_prescription":
            # Extract clinical headers
            pat_m = re.search(r"patient\s*(?:name)?\s*[:\-]\s*([^\n,]+)", text, re.IGNORECASE)
            doc_m = re.search(r"doctor\s*(?:name)?\s*[:\-]\s*([^\n,]+)", text, re.IGNORECASE) or re.search(r"(?:Dr\.|Doctor)\s+([A-Za-z\s\.\-]+?)(?:,|\n|$)", text)
            clinic_m = re.search(r"(?:clinic|hospital|health\s*center|care\s*hospital)\s*[:\-]?\s*([^\n,]+)", text, re.IGNORECASE) or re.search(r"([A-Za-z\s]+(?:Hospital|Clinic|Health Center|Care))", text)
            diag_m = re.search(r"diagnosis\s*[:\-]\s*([^\n,]+)", text, re.IGNORECASE)
            date_m = re.search(r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b", text)

            # Extract medications strictly after Rx: or numbered / dosage lines
            meds = []
            rx_section_active = False
            for line in text.split("\n"):
                line_str = line.strip()
                if not line_str:
                    continue
                if line_str.lower().startswith("rx") or "rx:" in line_str.lower():
                    rx_section_active = True
                    continue

                # Skip header lines
                lower_line = line_str.lower()
                if any(lower_line.startswith(h) for h in ("patient", "doctor", "dr.", "clinic", "hospital", "diagnosis", "date", "age:", "gender", "address", "phone")):
                    continue
                if any(w in lower_line for w in ("hospital", "clinic", "health center", "care hospital")):
                    continue

                # Only parse lines if rx_section is active or line has numbered bullet / strength unit
                has_bullet = bool(re.match(r"^\d+[\.\)]", line_str))
                has_strength = bool(re.search(r"\b\d+\s*(?:mg|ml|mcg|g|iu)\b", line_str, re.I))

                if rx_section_active or has_bullet or has_strength:
                    line_med_m = re.search(r"(?:^\d+[\.\)]\s*|(?:Tab|Cap|Syr|Inj)[:\s]+)?([A-Z][a-zA-Z0-9\-_]{2,25})\s+(\d+\s*(?:mg|ml|mcg|g|IU))?(?:\s*[\-:]\s*(.+))?", line_str, re.IGNORECASE)
                    if line_med_m:
                        cand_name = line_med_m.group(1).strip()
                        if cand_name.lower() not in ("patient", "doctor", "clinic", "hospital", "date", "diagnosis", "rx", "tablets", "capsules", "prescription", "instructions", "city", "care"):
                            strength = line_med_m.group(2).strip() if line_med_m.group(2) else None
                            details = line_med_m.group(3).strip() if line_med_m.group(3) else ""
                            freq = None
                            duration = None
                            if details:
                                freq_m = re.search(r"(once|twice|three\s*times|daily|bid|tid|qid|every\s*\d+\s*(?:hours|hrs))", details, re.I)
                                if freq_m:
                                    freq = freq_m.group(0).strip()
                                dur_m = re.search(r"(for\s*\d+\s*(?:days|weeks|months)|\d+\s*(?:days|weeks|months))", details, re.I)
                                if dur_m:
                                    duration = dur_m.group(0).strip()
                            meds.append({
                                "name": cand_name,
                                "dosage": strength,
                                "frequency": freq,
                                "duration": duration,
                                "instructions": details or None
                            })

            return {
                "patient_name": pat_m.group(1).strip() if pat_m else None,
                "doctor_name": doc_m.group(1).strip() if doc_m else None,
                "clinic_or_hospital": clinic_m.group(1).strip() if clinic_m else None,
                "date": date_m.group(1) if date_m else None,
                "diagnosis": diag_m.group(1).strip() if diag_m else None,
                "medications": meds[:10],
                "clinical_advice": None
            }
        elif schema_name == "medical_report":
            return {
                "patient_name": None,
                "date": None,
                "test_name": None,
                "test_results": [],
                "clinical_impression": None
            }
        kv_pairs = []
        sections = []
        takeaways = []
        metrics = []
        current_heading = "Extracted Content"
        current_points: List[str] = []
        for raw_line in text.splitlines():
            ln = raw_line.strip()
            if not ln:
                continue
            kv_m = re.match(r"^([A-Za-z][A-Za-z0-9\s/_-]{2,32}):\s+(.{2,180})$", ln)
            if kv_m and not ln.lower().startswith("http"):
                kv_pairs.append({"label": kv_m.group(1).strip(), "value": kv_m.group(2).strip()})
            hd_m = re.match(r"^(?:#{1,4}\s+|\[)([A-Za-z0-9][A-Za-z0-9\s,&:\-–/]{2,70})\]?$", ln)
            if hd_m and len(ln) <= 75:
                if current_points:
                    sections.append({"heading": current_heading, "key_points": current_points[:5]})
                    current_points = []
                current_heading = hd_m.group(1).strip()
            elif len(ln) >= 18:
                current_points.append(ln[:180])
                if len(takeaways) < 6:
                    takeaways.append(ln[:180])
            met_m = re.search(r"([A-Za-z][A-Za-z0-9\s]{2,25})[:=]\s*([0-9]+(?:\.[0-9]+)?\s*(?:mg|ml|%|g/dL|mmol/L|USD|INR|\$|₹)?)", ln, re.I)
            if met_m and len(metrics) < 8:
                metrics.append({"label": met_m.group(1).strip(), "value": met_m.group(2).strip()})
        if current_points:
            sections.append({"heading": current_heading, "key_points": current_points[:5]})

        return {
            "document_title": None,
            "key_value_fields": kv_pairs[:12],
            "sections": sections[:8],
            "metrics_and_numbers": metrics,
            "key_takeaways": takeaways,
        }
