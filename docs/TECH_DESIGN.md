# Technical Design Document (TDD)

## Project: CognivueAI (Infera)
**Document Version:** 1.0.0  
**Status:** Approved Architecture Baseline  
**Companion PRD:** `docs/PRD_v2.md`  

---

## 1. System Architecture & Component Topology

CognivueAI is structured as a decoupled client-server architecture consisting of a Next.js frontend, a FastAPI application service, an asynchronous worker pipeline, a hybrid relational/vector datastore, and dual-tier AI provider integrations.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        FRONTEND CLIENT LAYER                           │
│  Next.js 16 (App Router) + React 19 + Tailwind CSS v4                  │
│  - Document Workspace (3-column layout)                                │
│  - Ingestion Stepper & Live Progress Visualizer                        │
│  - Cytoscape/SVG Spatial Knowledge Graph Canvas                        │
│  - Multi-Perspective Lens & Council Debate Panels                      │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTPS / REST / SSE (Bearer JWT)
┌───────────────────────────────────▼────────────────────────────────────┐
│                         API GATEWAY & SERVICE                          │
│  FastAPI (Uvicorn ASGI)                                                │
│  ├── /api/v1/auth          (OAuth2 Password, JWT HS256, bcrypt)       │
│  ├── /api/v1/documents     (Upload, MIME Dispatch, Extraction State)  │
│  ├── /api/v1/collections   (Workspace & Document Groupings)            │
│  ├── /api/v1/query         (Hybrid Lexical + Vector Retrieval)         │
│  ├── /api/v1/conversations (Multi-turn RAG Grounding & Streaming)      │
│  ├── /api/v1/compare       (Multi-document Semantic Diff Matrix)      │
│  ├── /api/v1/extract       (JSON Schema Enforced Extraction)          │
│  └── /api/v1/ollama        (Model Config, Lenses, Council Debate)      │
└──────────┬────────────────────────┬──────────────────────┬─────────────┘
           │                        │                      │
┌──────────▼──────────────┐ ┌───────▼────────────────┐ ┌───▼─────────────┐
│    PROCESSING ENGINE    │ │    RETRIEVAL ENGINE    │ │   AI PROVIDERS  │
│ - PyMuPDF (PDF Native)  │ │ - BM25 Lexical Scorer  │ │ - Gemini Cloud  │
│ - Vision OCR (150 DPI)  │ │ - Dense Cosine Search  │ │   (1.5/2.0)     │
│ - python-docx (Word)    │ │ - Reciprocal Rank      │ │ - Ollama Local  │
│ - openpyxl / csv (Excel)│ │   Fusion (k=60)        │ │   (Llama 3.2,   │
│ - Structure Chunking    │ │ - Exact Phrase Boost   │ │    Mistral,     │
│   (1000ch, 150 overlap) │ │ - Section Header Boost │ │    Qwen 2.5)    │
└──────────┬──────────────┘ └────────────────────────┘ └─────────────────┘
           │
┌──────────▼─────────────────────────────────────────────────────────────┐
│                          PERSISTENCE LAYER                             │
│ - PostgreSQL 16 + pgvector (Production) / SQLite (Local Dev Mode)       │
│ - File System / Local Storage Volume (`./storage/uploads`)              │
│ - Redis 7 (Celery / Background Task Broker)                            │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Relational & Vector Data Model

### 2.1 Schema Definition (PostgreSQL 16 with pgvector)

```sql
-- Enable vector extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS vector;

-- Users & Authentication
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255),
    name VARCHAR(255),
    avatar VARCHAR(512),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_users_email ON users(email);

-- Collections (Workspaces)
CREATE TABLE collections (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_collections_user ON collections(user_id);

-- Documents
CREATE TABLE documents (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    collection_id VARCHAR(36) REFERENCES collections(id) ON DELETE SET NULL,
    name VARCHAR(255) NOT NULL,
    file_name VARCHAR(255) NOT NULL,
    mime_type VARCHAR(128) NOT NULL,
    file_size INTEGER NOT NULL,
    storage_path VARCHAR(1024) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'UPLOADING',
    error_message TEXT,
    page_count INTEGER DEFAULT 0,
    language VARCHAR(16),
    embedding_provider VARCHAR(64) DEFAULT 'gemini',
    embedding_model VARCHAR(64) DEFAULT 'text-embedding-004',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_documents_user ON documents(user_id);
CREATE INDEX idx_documents_status ON documents(status);

-- Document Pages
CREATE TABLE document_pages (
    id VARCHAR(36) PRIMARY KEY,
    document_id VARCHAR(36) NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_number INTEGER NOT NULL,
    text TEXT,
    image_url VARCHAR(1024),
    width INTEGER,
    height INTEGER,
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_document_pages_doc ON document_pages(document_id, page_number);

-- Document Chunks & Vector Embeddings
CREATE TABLE document_chunks (
    id VARCHAR(36) PRIMARY KEY,
    document_id VARCHAR(36) NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page_id VARCHAR(36) REFERENCES document_pages(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    chunk_type VARCHAR(32) NOT NULL DEFAULT 'TEXT',
    embedding VECTOR(768),
    metadata JSONB,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_chunks_doc ON document_chunks(document_id);
-- HNSW index for high-scale cosine similarity
CREATE INDEX idx_chunks_embedding_hnsw ON document_chunks 
USING hnsw (embedding vector_cosine_ops) 
WITH (m = 16, ef_construction = 64);

-- Knowledge Entities
CREATE TABLE entities (
    id VARCHAR(36) PRIMARY KEY,
    document_id VARCHAR(36) NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    type VARCHAR(64) NOT NULL,
    description TEXT,
    metadata JSONB
);
CREATE INDEX idx_entities_name ON entities(name);
CREATE INDEX idx_entities_type ON entities(type);

-- Facts (Subject-Predicate-Object Triples)
CREATE TABLE facts (
    id VARCHAR(36) PRIMARY KEY,
    document_id VARCHAR(36) NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    subject VARCHAR(255) NOT NULL,
    predicate VARCHAR(255) NOT NULL,
    object VARCHAR(255) NOT NULL,
    source_chunk_id VARCHAR(36) REFERENCES document_chunks(id) ON DELETE SET NULL,
    confidence FLOAT DEFAULT 0.95
);
CREATE INDEX idx_facts_spo ON facts(subject, predicate, object);

-- Relationships between Entities
CREATE TABLE relationships (
    id VARCHAR(36) PRIMARY KEY,
    document_id VARCHAR(36) NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    source_entity_id VARCHAR(36) NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    target_entity_id VARCHAR(36) NOT NULL REFERENCES entities(id) ON DELETE CASCADE,
    relationship_type VARCHAR(64) NOT NULL,
    source_evidence_id VARCHAR(36)
);

-- Conversations & Messages (RAG Chat)
CREATE TABLE conversations (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    document_id VARCHAR(36) REFERENCES documents(id) ON DELETE CASCADE,
    title VARCHAR(255) DEFAULT 'New Conversation',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE messages (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role VARCHAR(16) NOT NULL, -- 'user' | 'assistant'
    content TEXT NOT NULL,
    evidence JSONB,
    rag_status VARCHAR(32), -- 'SUPPORTED' | 'PARTIALLY_SUPPORTED' | 'INSUFFICIENT_EVIDENCE'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_messages_conversation ON messages(conversation_id);
```

### 2.2 Storage Layer Divergence: SQLite vs PostgreSQL + pgvector

| Capability | SQLite Local Dev Mode | PostgreSQL 16 + pgvector (Production) |
| :--- | :--- | :--- |
| **Vector Storage Format** | Serialized JSON text / array strings | Native `VECTOR(768)` binary storage |
| **Vector Indexing** | None (full table scan over document chunks) | HNSW (`vector_cosine_ops`) or IVFFlat |
| **Cosine Distance Computation** | Python in-memory `numpy.dot / (norm_q * norm_c)` | Database engine native operator `<=>` |
| **Scalability Limit** | $\sim 1,000$ chunks before query degradation | $\ge 1,000,000$ chunks with sub-50ms latency |
| **JSON Support** | Basic JSON1 extension text functions | Native binary indexed `JSONB` |
| **Concurrency** | File-level lock (serialized writes) | Multi-Version Concurrency Control (MVCC) |

---

## 3. Multimodal Ingestion Pipeline

### 3.1 MIME-Type Dispatch Matrix

| Extension | MIME Type | Extractor Class | Strategy |
| :--- | :--- | :--- | :--- |
| `.pdf` | `application/pdf` | `PDFExtractor` | PyMuPDF digital text extraction; falls back to 150 DPI page pixmap rendering + Vision OCR if native text $< 20$ chars. |
| `.docx` | `application/vnd.openxmlformats-officedocument.wordprocessingml.document` | `DocxExtractor` | `python-docx` parsing paragraph styles, `# Heading` syntax, and table row formatting. |
| `.xlsx` | `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` | `ExcelExtractor` | `openpyxl` sheet iteration, cell value serialization, table row formatting. |
| `.csv` | `text/csv` | `ExcelExtractor` | Standard `csv.reader` row join with pipe separators. |
| `.json` | `application/json` | `JSONExtractor` | Key-value hierarchy traversal and formatted code block packaging. |
| `.png`, `.jpg`, `.jpeg`, `.webp`, `.bmp`, `.tiff` | `image/*` | `ImageExtractor` | Binary header validation, dimension extraction (WebP VP8/VP8L/VP8X decoding), Gemini/Ollama Vision OCR. |

### 3.2 Ingestion State Transitions

```
[Upload Received]
       │
       ▼
  UPLOADING ──► Persist bytes to disk (`./storage/uploads/{id}_{filename}`)
       │
       ▼
   UPLOADED ──► Register metadata in `documents` table
       │
       ▼
  PROCESSING ──► Acquire background worker task lock
       │
       ▼
 EXTRACTING_TEXT ──► MIME dispatch -> page-by-page extraction & OCR
       │
       ▼
 EXTRACTING_ENTITIES ──► KnowledgeExtractor: entities, relationships, fact triples
       │
       ▼
 GENERATING_EMBEDDINGS ──► Chunking -> batch embed (Gemini text-embedding-004 / nomic-embed-text)
       │
       ▼
     READY ──► Available for RAG, Lens analysis, Compare, and Council debate
       │
   (On Error)
       ▼
    FAILED ──► Record descriptive `error_message` and release worker
```

---

## 4. Chunking Strategy & Retrieval Mechanics

### 4.1 Structure-Aware Chunking

The chunking algorithm (`app.processing.chunking.structured_chunk_text`) avoids naive fixed-window character slicing:
1. **Heading Detection:** Matches Markdown headers (`#`, `##`), numbered sections (`1.1`, `Section 2:`), and all-caps titles to establish hierarchical context tags (`section`).
2. **Table Boundary Protection:** Detects Markdown pipes (`|`) and boundary separators (`|---|`), preserving entire tabular structures within single chunks whenever possible.
3. **Sentence Boundary Splitting:** Large paragraphs exceeding `max_chunk_size` (1,000 characters) are split along sentence boundaries (`[.!?]`), with a trailing 150-character overlap tail attached to the succeeding chunk.
4. **Metadata Preservation:** Every chunk carries its parent `page_number`, `section` header, extraction method (`native` vs `ocr`), and `chunk_type` (`TEXT`, `TABLE`, `HEADER`).

### 4.2 Hybrid Retrieval & Score Fusion

Candidate retrieval executes a two-phase fusion pipeline:

1. **Semantic Vector Search:**
   $$S_{\text{semantic}} = \max\left(0, \frac{\vec{q} \cdot \vec{c}}{\|\vec{q}\|_2 \|\vec{c}\|_2}\right)$$
2. **Lexical BM25 Scoring:**
   Tokenized lowercase alphanumeric extraction with inverse document frequency (IDF) and term frequency normalization:
   $$\text{TF}_{\text{norm}} = \frac{\text{TF} \cdot (k_1 + 1)}{\text{TF} + k_1 \cdot (1 - b + b \cdot \frac{L_d}{L_{\text{avg}}})}$$
   where $k_1 = 1.5, b = 0.75$.
3. **Contextual Heuristic Boosts (Tunable Defaults):**
   - Exact phrase boost: $+3.0$ if normalized query string appears verbatim in chunk.
   - Section header boost: $+1.5$ if query tokens intersect chunk section metadata.
4. **Reciprocal Rank Fusion (RRF):**
   $$\text{RRF Score} = \frac{1.0}{60.0 + r_{\text{semantic}}} + \frac{1.0}{60.0 + r_{\text{keyword}}} + 0.005 \cdot \frac{S_{\text{keyword}}}{\max(S_{\text{keyword}})}$$
   Candidate chunks are sorted descending by RRF score, with top $K=5$ passed into the generation prompt.

---

## 5. Embedding Portability & Vector Space Isolation

### 5.1 The Incompatibility Problem
Embeddings generated by Google Gemini (`text-embedding-004`, 768 dimensions) and Ollama (`nomic-embed-text`, 768 dimensions) share identical vector dimensionality but inhabit **incompatible, non-orthogonal semantic topologies**. Directly computing dot products or cosine similarities between a Gemini query vector and a Nomic chunk vector produces mathematically invalid, randomized rankings.

### 5.2 Provider-Isolated Index Architecture
1. **Document-Level Provider Tagging:** The `documents` table records `embedding_provider` (`gemini` | `ollama`) and `embedding_model` (`text-embedding-004` | `nomic-embed-text`).
2. **Query Isolation Guard:** At query time, `retrieval_engine.search` verifies that the active query provider matches the document's stored vector provider.
3. **Re-Embedding Migration Worker:** When an administrator toggles the active provider from Gemini to Ollama (or vice versa) in `/settings`:
   - An asynchronous migration job is queued.
   - Chunks are re-processed through the newly selected provider's embedding endpoint in batches of 32.
   - Chunk embeddings are updated in place, and the parent document's `embedding_provider` tag is atomically updated.

---

## 6. AI Provider Implementations & Prompt Architecture

### 6.1 Provider Abstraction Layer (`AIProvider`)

Both providers implement a unified asynchronous interface:
```python
class AIProvider(ABC):
    async def generate(self, prompt: str, context: Optional[str] = None) -> str: ...
    async def generate_structured(self, prompt: str, schema: Dict[str, Any], context: Optional[str] = None) -> Dict[str, Any]: ...
    async def embed(self, text: str) -> List[float]: ...
    async def generate_from_image(self, prompt: str, image_bytes: bytes, mime_type: str = "image/png") -> str: ...
    async def generate_stream(self, prompt: str, context: Optional[str] = None) -> AsyncIterator[str]: ...
```

### 6.2 Prompt Templates

#### Multi-Perspective Lens Template (`/api/v1/ollama/lens`)
```text
System: You are an enterprise intelligence analyst. Analyze the provided document text through the '{lens_type}' lens perspective.
Perspective Definitions:
- legal_risk: Focus on uncapped liabilities, indemnification terms, jurisdiction, cancellation periods, and IP ownership.
- action_items: Focus on tactical implementation milestones, immediate fast wins, and execution deadlines.
- financial: Focus on budget allocations, penalty clauses, fee structures, and ROI targets.
- semantic: Focus on core architectural entities, target user segments, and overarching methodology.

Context Information:
{context}

Task: Output valid JSON conforming strictly to:
{
  "lens": "{lens_type}",
  "summary": "High-level analytical summary string",
  "items": [
    {
      "title": "Item title",
      "badge": "CATEGORY_TAG",
      "severity": "high" | "medium" | "low",
      "description": "Specific finding grounded in text",
      "impact": "Operational or legal consequence"
    }
  ]
}
```

#### 3-Agent Council Debate Template (`/api/v1/ollama/debate`)
```text
System: Simulate an expert multi-agent review panel evaluating the document titled '{document_title}'.
Panelists:
1. Auditor (Legal, Compliance & Liability Expert)
2. Strategist (Business Model, ROI & Growth Expert)
3. Operator (Engineering & Operational Execution Lead)

Context Information:
{context}

Task: Conduct a structured debate and output strictly valid JSON:
{
  "health_score": <integer between 1 and 100>,
  "verdict": "<APPROVED | APPROVED WITH CONDITIONS | REJECTED>",
  "agent_scores": {
    "auditor": <1-100>,
    "strategist": <1-100>,
    "operator": <1-100>
  },
  "debate_log": [
    {
      "agent": "Auditor" | "Strategist" | "Operator",
      "role": "Specific domain title",
      "comment": "Substantive critique or endorsement",
      "vote": "Approve" | "Caution" | "Reject"
    }
  ],
  "consensus_recommendations": [
    "Concrete actionable recommendation 1",
    "Concrete actionable recommendation 2"
  ]
}
```

---

## 7. Security, Isolation & Authentication

1. **Authentication:** Bearer token validation via JWT (HS256) signed with server secret key. Token payload carries `user_id` and token expiry (default: 8 days).
2. **Password Storage:** One-way salted hashing via `bcrypt` (work factor 12).
3. **Multi-Tenant Data Isolation:** Every query against `documents`, `collections`, `conversations`, and `document_chunks` explicitly includes `WHERE user_id = current_user.id`. In cross-document joins, defense-in-depth joins against `documents` ensure foreign keys cannot be traversed across users.
4. **File Storage Security:** Uploaded files are stripped of path traversal attempts (`os.path.basename`), prepended with random UUID prefixes, and stored in non-executable filesystem locations.
