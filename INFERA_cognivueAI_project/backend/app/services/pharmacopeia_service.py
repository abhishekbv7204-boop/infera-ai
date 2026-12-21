import re
import difflib
import logging
from typing import List, Dict, Any, Optional, Tuple
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class MedicationMatchSuggestion(BaseModel):
    original_ocr_text: str
    suggested_medicine_name: Optional[str] = None
    similarity_score: float = 0.0
    is_fuzzy_match: bool = False
    generic_name: Optional[str] = None
    therapeutic_class: Optional[str] = None
    common_strengths: List[str] = Field(default_factory=list)
    detected_strength: Optional[str] = None
    detected_dosage: Optional[str] = None
    detected_frequency: Optional[str] = None
    detected_duration: Optional[str] = None
    detected_route: Optional[str] = None
    detected_instructions: Optional[str] = None
    bounding_box: Optional[Dict[str, float]] = None
    ocr_model: Optional[str] = None
    confidence: Optional[float] = None
    verification_status: str = "unverified_candidate" # "unverified_candidate", "human_verified", "rejected"
    safety_advisory: str = (
        "CANDIDATE SUGGESTION ONLY: This medical interpretation is derived via algorithmic fuzzy matching. "
        "It MUST NOT be treated as a verified clinical prescription and MUST NOT be dispensed without explicit "
        "verification and sign-off by a registered pharmacist."
    )

class PharmacopeiaService:
    """
    Indian & International Pharmacopeia Vocabulary & Clinical Matching Engine for INFERA.
    
    Principles:
    1. Zero Silent Overwrite: Raw OCR output is preserved verbatim.
    2. Zero Hallucination: Never invent missing dosages or unstated drugs.
    3. Non-Verified Candidates: Suggestions are explicitly marked for human pharmacist verification.
    """

    # Comprehensive formulary of widely prescribed medications (Generics & Indian Brands)
    FORMULARY: List[Dict[str, Any]] = [
        {"brand": "Pantocid", "generic": "Pantoprazole", "class": "Proton Pump Inhibitor (PPI)", "strengths": ["20mg", "40mg"], "route": "Oral"},
        {"brand": "Pantodac", "generic": "Pantoprazole", "class": "Proton Pump Inhibitor (PPI)", "strengths": ["20mg", "40mg"], "route": "Oral"},
        {"brand": "Pan-D", "generic": "Pantoprazole + Domperidone", "class": "PPI + Antiemetic", "strengths": ["40mg/30mg"], "route": "Oral"},
        {"brand": "Pan-40", "generic": "Pantoprazole", "class": "PPI", "strengths": ["40mg"], "route": "Oral"},
        {"brand": "Dolo", "generic": "Paracetamol", "class": "Analgesic / Antipyretic", "strengths": ["500mg", "650mg"], "route": "Oral"},
        {"brand": "Calpol", "generic": "Paracetamol", "class": "Analgesic / Antipyretic", "strengths": ["250mg", "500mg", "650mg"], "route": "Oral"},
        {"brand": "Augmentin", "generic": "Amoxicillin + Clavulanic Acid", "class": "Antibiotic (Penicillin)", "strengths": ["375mg", "625mg", "1g"], "route": "Oral"},
        {"brand": "Clavam", "generic": "Amoxicillin + Clavulanic Acid", "class": "Antibiotic (Penicillin)", "strengths": ["375mg", "625mg"], "route": "Oral"},
        {"brand": "Moxikind-CV", "generic": "Amoxicillin + Clavulanic Acid", "class": "Antibiotic", "strengths": ["625mg"], "route": "Oral"},
        {"brand": "Azithral", "generic": "Azithromycin", "class": "Antibiotic (Macrolide)", "strengths": ["250mg", "500mg"], "route": "Oral"},
        {"brand": "Azee", "generic": "Azithromycin", "class": "Antibiotic (Macrolide)", "strengths": ["250mg", "500mg"], "route": "Oral"},
        {"brand": "Cifran", "generic": "Ciprofloxacin", "class": "Antibiotic (Fluoroquinolone)", "strengths": ["250mg", "500mg"], "route": "Oral"},
        {"brand": "Ciplox", "generic": "Ciprofloxacin", "class": "Antibiotic (Fluoroquinolone)", "strengths": ["250mg", "500mg"], "route": "Oral"},
        {"brand": "Zifi", "generic": "Cefixime", "class": "Antibiotic (Cephalosporin)", "strengths": ["100mg", "200mg"], "route": "Oral"},
        {"brand": "Taxim-O", "generic": "Cefixime", "class": "Antibiotic (Cephalosporin)", "strengths": ["100mg", "200mg"], "route": "Oral"},
        {"brand": "Montair-LC", "generic": "Montelukast + Levocetirizine", "class": "Antiallergic / Antiasthmatic", "strengths": ["10mg/5mg"], "route": "Oral"},
        {"brand": "Levocet", "generic": "Levocetirizine", "class": "Antihistamine", "strengths": ["5mg"], "route": "Oral"},
        {"brand": "Cetzine", "generic": "Cetirizine", "class": "Antihistamine", "strengths": ["10mg"], "route": "Oral"},
        {"brand": "Allegra", "generic": "Fexofenadine", "class": "Antihistamine", "strengths": ["120mg", "180mg"], "route": "Oral"},
        {"brand": "Telma", "generic": "Telmisartan", "class": "Antihypertensive (ARB)", "strengths": ["20mg", "40mg", "80mg"], "route": "Oral"},
        {"brand": "Telma-H", "generic": "Telmisartan + Hydrochlorothiazide", "class": "Antihypertensive", "strengths": ["40mg/12.5mg"], "route": "Oral"},
        {"brand": "Glycomet", "generic": "Metformin", "class": "Antidiabetic (Biguanide)", "strengths": ["500mg", "850mg", "1000mg"], "route": "Oral"},
        {"brand": "Glycomet-GP", "generic": "Metformin + Glimepiride", "class": "Antidiabetic", "strengths": ["500mg/1mg", "500mg/2mg"], "route": "Oral"},
        {"brand": "Ecosprin", "generic": "Aspirin", "class": "Antiplatelet", "strengths": ["75mg", "150mg"], "route": "Oral"},
        {"brand": "Atorva", "generic": "Atorvastatin", "class": "Lipid-Lowering (Statin)", "strengths": ["10mg", "20mg", "40mg"], "route": "Oral"},
        {"brand": "Lipivas", "generic": "Atorvastatin", "class": "Lipid-Lowering (Statin)", "strengths": ["10mg", "20mg"], "route": "Oral"},
        {"brand": "Emeset", "generic": "Ondansetron", "class": "Antiemetic", "strengths": ["4mg", "8mg"], "route": "Oral/IV"},
        {"brand": "Ondem", "generic": "Ondansetron", "class": "Antiemetic", "strengths": ["4mg", "8mg"], "route": "Oral"},
        {"brand": "Combiflam", "generic": "Ibuprofen + Paracetamol", "class": "NSAID + Analgesic", "strengths": ["400mg/325mg"], "route": "Oral"},
        {"brand": "Voveran", "generic": "Diclofenac", "class": "NSAID", "strengths": ["50mg", "75mg"], "route": "Oral/Topical/IM"},
        {"brand": "Zerodol-SP", "generic": "Aceclofenac + Paracetamol + Serratiopeptidase", "class": "NSAID + Enzyme", "strengths": ["100mg/325mg/15mg"], "route": "Oral"},
        {"brand": "Becosules", "generic": "B-Complex + Vitamin C", "class": "Multivitamin Supplement", "strengths": ["Capsule"], "route": "Oral"},
        {"brand": "Shelcal", "generic": "Calcium + Vitamin D3", "class": "Nutritional Supplement", "strengths": ["500mg"], "route": "Oral"},
        {"brand": "Liv-52", "generic": "Hepatoprotective Herbal", "class": "Liver Supplement", "strengths": ["Tablet", "Syrup"], "route": "Oral"},
        {"brand": "Ascoril-LS", "generic": "Levosalbutamol + Ambroxol + Guaifenesin", "class": "Cough Expectorant", "strengths": ["Syrup"], "route": "Oral"},
        {"brand": "Benadryl", "generic": "Diphenhydramine", "class": "Cough Syrup", "strengths": ["Syrup"], "route": "Oral"}
    ]

    # Common frequency regex patterns
    FREQ_PATTERNS = [
        (r"\b1-0-1\b", "Twice daily (Morning & Night)"),
        (r"\b1-1-1\b", "Three times daily (Morning, Afternoon & Night)"),
        (r"\b1-0-0\b", "Once daily (Morning)"),
        (r"\b0-0-1\b", "Once daily (Night)"),
        (r"\b0-1-0\b", "Once daily (Afternoon)"),
        (r"\bOD\b", "Once daily (OD)"),
        (r"\bBD\b|\bBID\b", "Twice daily (BD)"),
        (r"\bTDS\b|\bTID\b", "Three times daily (TDS)"),
        (r"\bQID\b", "Four times daily (QID)"),
        (r"\bSOS\b|\bPRN\b", "As needed / when necessary (SOS)"),
        (r"\bSTAT\b", "Immediately / single dose (STAT)"),
        (r"\bHS\b", "At bedtime (HS)")
    ]

    # Dosage/Strength regex patterns
    STRENGTH_PATTERN = re.compile(r"\b(\d+(?:\.\d+)?\s*(?:mg|mcg|gm|g|ml|iu|%))\b", re.IGNORECASE)
    DURATION_PATTERN = re.compile(r"\b(\d+\s*(?:day|days|d|week|weeks|wk|month|months|m))\b", re.IGNORECASE)
    DOSAGE_PATTERN = re.compile(r"\b(1|2|1/2|half|one|two)\s*(?:tab|tablet|cap|capsule|puff|puffs|drop|drops|tsp|tbsp)\b", re.IGNORECASE)

    @classmethod
    def match_medication_line(
        cls,
        raw_line: str,
        bounding_box: Optional[Dict[str, float]] = None,
        ocr_model: Optional[str] = None,
        confidence: Optional[float] = None
    ) -> MedicationMatchSuggestion:
        """
        Parses a single raw OCR medication line, extracts explicit strength/frequency/duration,
        and looks up pharmaceutical vocabulary suggestions via fuzzy matching without overwriting raw text.
        """
        clean_line = raw_line.strip()

        # 1. Extract explicit strength (e.g. 500mg, 40mg, 10ml)
        detected_strength = None
        s_match = cls.STRENGTH_PATTERN.search(clean_line)
        if s_match:
            detected_strength = s_match.group(1).strip()

        # 2. Extract explicit duration (e.g. 5 days, 1 week)
        detected_duration = None
        d_match = cls.DURATION_PATTERN.search(clean_line)
        if d_match:
            detected_duration = d_match.group(1).strip()

        # 3. Extract explicit dosage (e.g. 1 tab, 2 puffs)
        detected_dosage = None
        dos_match = cls.DOSAGE_PATTERN.search(clean_line)
        if dos_match:
            detected_dosage = dos_match.group(0).strip()

        # 4. Extract explicit frequency (e.g. 1-0-1, OD, BD, SOS)
        detected_freq = None
        for pattern, label in cls.FREQ_PATTERNS:
            if re.search(pattern, clean_line, re.IGNORECASE):
                detected_freq = label
                break

        # 5. Extract instructions (e.g. after food, before food)
        detected_inst = None
        if re.search(r"after (?:food|meal|meals)|post[- ]meal|a/f", clean_line, re.IGNORECASE):
            detected_inst = "Take after meals"
        elif re.search(r"before (?:food|meal|meals)|empty stomach|pre[- ]meal|b/f", clean_line, re.IGNORECASE):
            detected_inst = "Take before meals / on empty stomach"

        # 6. Extract candidate drug name tokens
        # Strip out detected frequency, dosage, and numbers to isolate drug word
        candidate_tokens = clean_line
        if detected_strength:
            candidate_tokens = candidate_tokens.replace(detected_strength, "")
        if detected_duration:
            candidate_tokens = candidate_tokens.replace(detected_duration, "")
        # Remove common prefixes like 'Tab', 'Cap', 'Syp', 'Inj', 'Rx'
        candidate_tokens = re.sub(r"^(?:Tab|Tablet|Cap|Capsule|Syp|Syrup|Inj|Injection|Rx|R/x)\.?\s*", "", candidate_tokens, flags=re.IGNORECASE).strip()

        best_brand = None
        best_generic = None
        best_class = None
        best_strengths: List[str] = []
        best_route = None
        max_sim = 0.0

        # Token fuzzy matching against formulary
        query_word = candidate_tokens.split()[0] if candidate_tokens.split() else candidate_tokens
        query_clean = re.sub(r"[^a-zA-Z]", "", query_word).lower()

        if len(query_clean) >= 3:
            for entry in cls.FORMULARY:
                b_name = entry["brand"].lower()
                g_name = entry["generic"].lower()

                # Ratio matching
                sim_b = difflib.SequenceMatcher(None, query_clean, b_name).ratio()
                sim_g = difflib.SequenceMatcher(None, query_clean, g_name).ratio()
                cur_max = max(sim_b, sim_g)

                # Prioritize prefix match (doctors write first 3-4 letters clearly then loop)
                if b_name.startswith(query_clean[:4]) and len(query_clean) >= 4:
                    cur_max = max(cur_max, 0.85)
                elif b_name.startswith(query_clean[:3]) and len(query_clean) >= 3:
                    cur_max = max(cur_max, 0.76)

                if cur_max > max_sim:
                    max_sim = cur_max
                    best_brand = entry["brand"]
                    best_generic = entry["generic"]
                    best_class = entry["class"]
                    best_strengths = entry["strengths"]
                    best_route = entry["route"]

        is_match = max_sim >= 0.72

        return MedicationMatchSuggestion(
            original_ocr_text=clean_line,
            suggested_medicine_name=best_brand if is_match else None,
            similarity_score=round(max_sim, 2),
            is_fuzzy_match=is_match and max_sim < 0.99,
            generic_name=best_generic if is_match else None,
            therapeutic_class=best_class if is_match else None,
            common_strengths=best_strengths if is_match else [],
            detected_strength=detected_strength,
            detected_dosage=detected_dosage,
            detected_frequency=detected_freq,
            detected_duration=detected_duration,
            detected_route=best_route if is_match else None,
            detected_instructions=detected_inst,
            bounding_box=bounding_box,
            ocr_model=ocr_model,
            confidence=confidence,
            verification_status="unverified_candidate"
        )

# Global singleton
pharmacopeia_service = PharmacopeiaService()
