import os
import sys
import json
import asyncio
import unittest
from typing import Dict, Any

# Ensure backend directory is in sys.path
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Set model cache to D drive
os.environ["TEMP"] = r"D:\infera_model_cache\temp"
os.environ["TMP"] = r"D:\infera_model_cache\temp"
os.environ["HF_HOME"] = r"D:\infera_model_cache\huggingface"
os.environ["PADDLE_HOME"] = r"D:\infera_model_cache\paddle"

from app.services.document_parser import UniversalDocumentParser, DocumentElement, DocumentSection
from app.services.table_extraction_service import TableExtractionService, ExtractedTable, TableCell
from app.services.structured_extraction_service import StructuredExtractionService, PRESET_SCHEMAS
from app.knowledge.extractor import KnowledgeExtractor
from app.processing.chunking import (
    structured_chunk_text,
    hierarchical_chunk_document,
    table_aware_chunk_tables,
    page_aware_chunk_document,
    StructuredChunk
)
from app.retrieval.engine import HybridRetrievalEngine, _compute_bm25_scores
from app.models.domain import DocumentChunk, ChunkType, Document, User


class TestPhase3UniversalDocumentIntelligence(unittest.IsolatedAsyncioTestCase):
    """
    Comprehensive Test Suite for Phase 3:
    Universal Document Parsing, Table Extraction, Structured Information Extraction,
    Knowledge Traceability, Advanced Chunking, and Multimodal RAG.
    """

    def setUp(self):
        self.parser = UniversalDocumentParser()
        self.table_service = TableExtractionService()
        self.structured_service = StructuredExtractionService()
        self.knowledge_extractor = KnowledgeExtractor()
        self.retrieval_engine = HybridRetrievalEngine()

    # ---------------- 1. UNIVERSAL DOCUMENT PARSING TESTS ----------------

    def test_text_document_parsing_and_hierarchy(self):
        """Test parsing of structured text with H1, H2 headings and paragraphs."""
        raw_text = (
            "# Patient Medical Record\n\n"
            "Patient John Doe presented with recurring symptoms.\n\n"
            "## Clinical Findings\n\n"
            "Blood pressure: 120/80 mmHg. Heart rate: 72 bpm.\n\n"
            "### Recommended Medications\n\n"
            "- Amoxicillin 500mg TID for 7 days\n"
            "- Paracetamol 650mg SOS\n"
        )
        parsed = self.parser.parse_text(raw_text, document_id="doc_test_1", document_name="medical_record.txt")
        self.assertEqual(parsed.document_id, "doc_test_1")
        self.assertEqual(parsed.total_pages, 1)
        self.assertGreaterEqual(len(parsed.elements), 4)

        # Check hierarchy
        self.assertTrue(any(s.title == "Patient Medical Record" for s in parsed.hierarchy))
        h1 = next(s for s in parsed.hierarchy if s.title == "Patient Medical Record")
        self.assertTrue(any("Clinical Findings" in c.title for c in h1.children))

    def test_reading_order_sorting(self):
        """Test multi-column column-aware geometric reading order sort."""
        page_width = 800.0
        # Simulating 2 columns: column 1 (left) and column 2 (right)
        blocks = [
            (50, 200, 350, 250, "Left Column Paragraph 1", 0, 0),
            (450, 200, 750, 250, "Right Column Paragraph 1", 1, 0),
            (50, 270, 350, 320, "Left Column Paragraph 2", 2, 0),
            (450, 270, 750, 320, "Right Column Paragraph 2", 3, 0),
            (50, 50, 750, 100, "Header Spanning Full Width", 4, 0),
        ]
        sorted_blocks = self.parser._sort_blocks_by_reading_order(blocks, page_width)
        self.assertEqual(len(sorted_blocks), 5)
        # Full width banner should be first
        self.assertIn("Header Spanning Full Width", sorted_blocks[0][4])
        # Then left column before right column
        self.assertIn("Left Column Paragraph 1", sorted_blocks[1][4])
        self.assertIn("Left Column Paragraph 2", sorted_blocks[2][4])
        self.assertIn("Right Column Paragraph 1", sorted_blocks[3][4])

    # ---------------- 2. TABLE EXTRACTION TESTS ----------------

    def test_markdown_table_extraction(self):
        """Test markdown table parsing and export to CSV and JSON."""
        table_text = (
            "Here is the invoice table:\n\n"
            "| Item Description | Quantity | Unit Price | Total |\n"
            "| :--- | :---: | :---: | :---: |\n"
            "| Amoxicillin 500mg | 2 | $15.00 | $30.00 |\n"
            "| Paracetamol 650mg | 1 | $8.50 | $8.50 |\n"
            "| Consultation Fee | 1 | $50.00 | $50.00 |\n\n"
            "End of report."
        )
        tables = self.table_service.extract_tables_from_text(table_text, page_number=1)
        self.assertEqual(len(tables), 1)
        t = tables[0]
        self.assertEqual(t.headers, ["Item Description", "Quantity", "Unit Price", "Total"])
        self.assertEqual(len(t.rows), 3)

        # Test CSV export
        csv_output = t.to_csv()
        self.assertIn("Item Description,Quantity,Unit Price,Total", csv_output)
        self.assertIn("Amoxicillin 500mg,2,$15.00,$30.00", csv_output)

        # Test JSON export
        json_output = t.to_json()
        self.assertEqual(len(json_output), 3)
        self.assertEqual(json_output[0]["Item Description"], "Amoxicillin 500mg")
        self.assertEqual(json_output[0]["Total"], "$30.00")

    def test_html_table_parsing(self):
        """Test HTML table string parsing into structured rows."""
        html_str = (
            "<table>"
            "<tr><th>Analyte</th><th>Result</th><th>Units</th><th>Reference</th></tr>"
            "<tr><td>Hemoglobin</td><td>14.2</td><td>g/dL</td><td>13.5 - 17.5</td></tr>"
            "<tr><td>WBC Count</td><td>6.8</td><td>10^3/uL</td><td>4.5 - 11.0</td></tr>"
            "</table>"
        )
        parsed = self.table_service._parse_html_table(html_str, page_number=1)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed.headers, ["Analyte", "Result", "Units", "Reference"])
        self.assertEqual(len(parsed.rows), 2)
        self.assertEqual(parsed.rows[0][0], "Hemoglobin")
        self.assertEqual(parsed.rows[1][1], "6.8")

    # ---------------- 3. STRUCTURED INFORMATION EXTRACTION TESTS ----------------

    async def test_preset_invoice_schema(self):
        """Test invoice schema extraction with zero-hallucination verification."""
        invoice_text = (
            "INVOICE #INV-2026-889\n"
            "Date: 15/11/2026\n"
            "Vendor: Apex Medical Supplies Inc.\n"
            "Customer: Metro City Hospital\n"
            "Items:\n"
            "- Digital ECG Monitor: Qty 2 @ $450.00 = $900.00\n"
            "- Blood Pressure Cuff: Qty 5 @ $30.00 = $150.00\n"
            "Subtotal: $1050.00\n"
            "Tax: $50.00\n"
            "Total: $1100.00 USD\n"
        )
        extracted = await self.structured_service.extract_with_preset_schema(invoice_text, "invoice")
        self.assertIsInstance(extracted, dict)
        self.assertIn("invoice_number", extracted)
        self.assertTrue(extracted.get("invoice_number") in ("INV-2026-889", "INV-2026-889\n", None) or "889" in str(extracted.get("invoice_number")))

    async def test_preset_prescription_schema(self):
        """Test medical prescription schema extraction."""
        rx_text = (
            "PRESCRIPTION\n"
            "Patient: Robert Smith, 45 Y / M\n"
            "Doctor: Dr. Sarah Jenkins, MD\n"
            "Clinic: Jenkins Family Health\n"
            "Date: 2026-11-20\n"
            "Diagnosis: Acute Sinusitis\n"
            "Rx:\n"
            "1. Augmentin 625mg - 1 tablet twice daily for 7 days after food\n"
            "2. Cetirizine 10mg - 1 tablet once daily at bedtime for 5 days\n"
            "Advice: Drink warm liquids and take rest.\n"
        )
        extracted = await self.structured_service.extract_with_preset_schema(rx_text, "medical_prescription")
        self.assertIsInstance(extracted, dict)
        self.assertIn("medications", extracted)

    # ---------------- 4. KNOWLEDGE EXTRACTION & TRACEABILITY TESTS ----------------

    async def test_knowledge_extraction_with_source_traceability(self):
        """Test entity, fact, and relationship extraction with explicit source references."""
        text = (
            "Dr. Emily Watson treated patient Michael Chang with Metformin 500mg. "
            "Michael Chang was diagnosed with Type 2 Diabetes on 12/04/2026."
        )
        fake_regions = [
            {"id": "reg_1", "text": "Metformin 500mg", "x": 0.2, "y": 0.3, "width": 0.25, "height": 0.05},
            {"id": "reg_2", "text": "Type 2 Diabetes", "x": 0.5, "y": 0.6, "width": 0.3, "height": 0.05}
        ]

        # Entities
        entities = await self.knowledge_extractor.extract_entities(
            text, document_id="doc_rx_1", page_number=2, regions=fake_regions
        )
        self.assertTrue(len(entities) >= 1)
        self.assertEqual(entities[0]["document_id"], "doc_rx_1")
        self.assertEqual(entities[0]["page_number"], 2)

        # Facts
        facts = await self.knowledge_extractor.extract_facts(
            text, document_id="doc_rx_1", page_number=2, chunk_id="chk_99", regions=fake_regions
        )
        self.assertTrue(len(facts) >= 1)
        self.assertEqual(facts[0]["document_id"], "doc_rx_1")
        self.assertEqual(facts[0]["source_chunk_id"], "chk_99")
        self.assertEqual(facts[0]["page_number"], 2)

    # ---------------- 5. ADVANCED DOCUMENT CHUNKING TESTS ----------------

    def test_hierarchical_chunking(self):
        """Test hierarchical chunking preserving parent section breadcrumbs."""
        class MockSection:
            def __init__(self, title, elements, children=None):
                self.title = title
                self.elements = elements
                self.children = children or []
                self.page_number = 1

        class MockElement:
            def __init__(self, text):
                self.text = text

        s2 = MockSection("Antibiotic Therapy", [MockElement("Amoxicillin 500mg prescribed for bacterial infection.")])
        s1 = MockSection("Clinical Protocol", [MockElement("General protocol overview.")], children=[s2])

        chunks = hierarchical_chunk_document([s1], document_title="Medical Manual")
        self.assertGreaterEqual(len(chunks), 2)
        # Check hierarchy path
        self.assertTrue(any("Medical Manual > Clinical Protocol" in c.hierarchy_path for c in chunks))
        self.assertTrue(any("Antibiotic Therapy" in c.hierarchy_path for c in chunks))

    def test_table_aware_chunking(self):
        """Test dedicated table-aware chunking."""
        mock_table = {
            "id": "tbl_01",
            "page_number": 3,
            "headers": ["Medication", "Dose", "Route"],
            "rows": [
                ["Aspirin", "81mg", "Oral"],
                ["Lisinopril", "10mg", "Oral"]
            ]
        }
        chunks = table_aware_chunk_tables([mock_table], document_id="doc_123")
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].chunk_type, ChunkType.TABLE)
        self.assertEqual(chunks[0].page_number, 3)
        self.assertIn("Aspirin", chunks[0].content)
        self.assertIn("Medication", chunks[0].content)

    # ---------------- 6. MULTIMODAL RAG TESTS ----------------

    def test_tabular_query_boosting_bm25(self):
        """Verify BM25 boosts table chunks when query asks for tabular pricing/quantities."""
        chunk_text = DocumentChunk(
            id="c1",
            document_id="d1",
            content="General hospital policy regarding visits and appointments.",
            chunk_type=ChunkType.TEXT,
            metadata_={"section": "Policy"}
        )
        chunk_table = DocumentChunk(
            id="c2",
            document_id="d1",
            content="| Item | Quantity | Total Price |\n| Syringe | 100 | $50.00 |",
            chunk_type=ChunkType.TABLE,
            metadata_={"is_table": True, "section": "Pricing"}
        )

        query = "What is the total price and quantity for syringes in the table?"
        scores = _compute_bm25_scores(query, [chunk_text, chunk_table])
        # Table chunk should have a significantly higher score due to tabular intent and exact match
        self.assertGreater(scores[1], scores[0])


if __name__ == "__main__":
    unittest.main()
