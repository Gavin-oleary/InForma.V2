# Vector Database Integration Analysis
**Date:** October 22, 2025  
**Purpose:** Integrate doc_analysis enrichment outputs with private-gpt RAG system

---

## Executive Summary

**Problem Identified:** The doc_analysis project extracts rich enrichment metadata (process_category, item_type, department, etc.) but **never populates the vector database** with this metadata. This prevents the RAG system from using enrichment data for filtered retrieval.

**Root Cause:** Missing pipeline phase to transfer enrichment metadata from Python objects → PostgreSQL vector DB

**Solution:** Create new pipeline phase + update schema to properly store and structure enrichment metadata for RAG compatibility

---

## System Comparison

### Private-GPT (RAG) System Requirements

**What it expects:**
```python
# LlamaIndex Document format
Document(
    text="content here",
    metadata={
        "doc_id": "unique_id",
        "file_name": "document.pdf",
        "file_type": "pdf",
        "source_type": "local",
        "source_path": "/path/to/file",
        # CUSTOM METADATA FOR FILTERING:
        "department": "Engineering",
        "process_category": "Quality Assurance",
        "item_type": "Procedure",
        "document_type": "WI",
        # ... any other enrichment fields
    }
)
```

**How metadata is used:**
1. **Ingestion:** Metadata stored in JSONB column during document ingestion
2. **Retrieval:** Filtered queries like "find documents where department='Engineering' AND process_category='QA'"
3. **Context:** Metadata excluded from LLM context to save tokens
4. **Embeddings:** Metadata NOT embedded (excluded_embed_metadata_keys)

**Key Features:**
- Metadata filters support operators: `eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `contains`, `startswith`, `endswith`
- AND/OR filter combinations
- Field discovery (get available metadata fields)
- Value enumeration (get unique values for a field)

---

### Doc_Analysis Current State

**What it produces:**
```python
# Document object after enrichment
Document(
    id="doc_123",
    filename="WI-A-1234.docx",
    path="/docs/WI-A-1234.docx",
    content="full text...",
    department="Engineering",  # ✅ EXTRACTED
    doc_type="Work Instruction",  # ✅ EXTRACTED
    entities=[
        {
            "type": "process_category",  # ✅ EXTRACTED
            "text": "Inspection",
            "confidence": 0.85
        },
        {
            "type": "item_type",  # ✅ EXTRACTED
            "text": "Hardware",
            "confidence": 0.90
        }
    ]
)
```

**What's missing:**
```python
# Current vector DB insert (line 146-192 of vector_service.py)
await vector_service.insert_document_embeddings(
    doc_id="doc_123",
    chunks=chunks,
    metadata=None  # ❌ NO METADATA PASSED!
)
```

**The Gap:**
1. ✅ Enrichment data **exists** in Python objects
2. ❌ Enrichment data **never inserted** into vector DB
3. ❌ No pipeline phase connects enrichment → vector DB
4. ❌ Current schema doesn't have indexed metadata fields

---

## The Missing Link: Why Vector DB is Empty

### Current Pipeline Flow

```
Phase 00: Preprocessing
  ↓ documents (basic info only)
Phase 01: Schema Discovery
  ↓ schema + documents
Phase 02: Interactive Engagement
  ↓ clarifications
Phase 03: Baseline Extraction
  ↓ documents_with_baseline (entities added to doc objects)
Phase 04: LLM Enrichment
  ↓ documents_enriched (MORE entities added to doc objects)
Phase 05: Artifact Creation
  ↓ JSON/CSV exports
Phase 06: [MISSING - VECTOR DB POPULATION]  ❌ THIS IS THE PROBLEM
Phase 07: Conflict Detection
  ↓ conflict reports
Phase 08: Knowledge Graph
  ↓ Neo4j cypher (entities go to graph DB)
Phase 09: Generate Reports
  ↓ final reports
```

**What should happen:**
```
Phase 06: Vector DB Population (NEW!)
  Input:  documents_enriched (from Phase 04)
  Process:
    1. Extract enrichment metadata from each document
    2. Chunk document content (for embeddings)
    3. Generate embeddings for chunks
    4. Insert chunks + embeddings + metadata into PostgreSQL
  Output: Vector DB populated with searchable metadata
```

---

## Detailed Gap Analysis

### 1. Metadata Not Being Captured

**Current Code (phase_04_llm_enrichment.py):**
```python
# Entities are added to document.entities list
doc.entities.append({
    'type': 'process_category',
    'text': 'Inspection',
    'confidence': 0.85
})

# BUT: This never gets saved to vector DB!
```

**What's needed:**
```python
# Extract metadata from entities
metadata = extract_metadata_from_document(doc)
# metadata = {
#     'department': 'Engineering',
#     'process_category': 'Inspection',
#     'item_type': 'Hardware',
#     'document_type': 'WI',
#     ...
# }

# Insert with metadata
await vector_service.insert_document_embeddings(
    doc_id=doc.id,
    chunks=chunks,
    metadata=metadata  # ✅ NOW INCLUDED
)
```

---

### 2. Schema Not Optimized for Retrieval

**Current Schema (src/services/vector_service.py, lines 91-101):**
```sql
CREATE TABLE IF NOT EXISTS document_embeddings (
    id SERIAL PRIMARY KEY,
    doc_id VARCHAR(50) NOT NULL,
    chunk_id VARCHAR(100) NOT NULL,
    content TEXT NOT NULL,
    embedding vector(384) NOT NULL,
    metadata JSONB,  -- ✅ Exists but not indexed
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(doc_id, chunk_id)
);

-- Indexes:
-- ✅ Vector similarity index (HNSW)
-- ✅ doc_id index
-- ❌ NO metadata field indexes
```

**What's needed for RAG:**
```sql
-- Add GIN index for JSONB metadata (enables fast filtering)
CREATE INDEX IF NOT EXISTS document_embeddings_metadata_idx 
ON document_embeddings 
USING gin (metadata jsonb_path_ops);

-- Add indexes on commonly filtered fields
CREATE INDEX IF NOT EXISTS document_embeddings_department_idx 
ON document_embeddings ((metadata->>'department'));

CREATE INDEX IF NOT EXISTS document_embeddings_doc_type_idx 
ON document_embeddings ((metadata->>'document_type'));

CREATE INDEX IF NOT EXISTS document_embeddings_process_category_idx 
ON document_embeddings ((metadata->>'process_category'));
```

---

### 3. No Data Export Format for RAG

**Problem:** Even if we populate the vector DB, private-gpt can't directly read our PostgreSQL.

**Solution:** Export to LlamaIndex-compatible format

**Option A: Direct PostgreSQL Connection**
- Private-GPT reads from our PostgreSQL
- Requires configuring private-gpt to use our database
- Table schema must match expectations

**Option B: JSON Export for Ingestion**
```json
[
  {
    "doc_id": "doc_123",
    "text": "Full document text or chunk",
    "metadata": {
      "file_name": "WI-A-1234.docx",
      "file_type": "docx",
      "source_type": "local",
      "source_path": "/path/to/WI-A-1234.docx",
      "department": "Engineering",
      "document_type": "Work Instruction",
      "process_category": "Inspection",
      "item_type": "Hardware",
      "created_at": "2025-10-22T00:00:00Z"
    }
  }
]
```

**Option C: LlamaIndex Document Pickle**
- Export as serialized LlamaIndex Document objects
- Private-GPT can directly load these
- Preserves all metadata and structure

---

## Solution Design

### Phase 06: Vector DB Population (NEW PHASE)

**Purpose:** Transfer enrichment metadata from Python objects into vector database

**Input:**
- `documents_enriched` (from Phase 04)
- Vector service configuration

**Process:**

1. **Metadata Extraction**
   ```python
   def extract_metadata_from_document(doc) -> dict:
       """Extract all enrichment metadata from document"""
       
       metadata = {
           # Basic metadata
           'doc_id': doc.id,
           'file_name': doc.filename,
           'file_type': doc.file_type,
           'source_type': 'local',
           'source_path': doc.path,
           
           # Document classification
           'department': doc.department,
           'document_type': doc.doc_type,
           
           # Extract from entities
           'process_category': None,
           'item_type': None,
           'status': None,
           'priority': None,
       }
       
       # Extract specific entity types
       for entity in doc.entities:
           entity_type = entity.get('type', '').lower()
           entity_text = entity.get('text', '')
           
           if entity_type == 'process_category':
               metadata['process_category'] = entity_text
           elif entity_type == 'item_type':
               metadata['item_type'] = entity_text
           elif entity_type == 'status':
               metadata['status'] = entity_text
           elif entity_type == 'priority':
               metadata['priority'] = entity_text
       
       return metadata
   ```

2. **Chunking Strategy**
   ```python
   # Use existing DocumentChunker
   chunks = DocumentChunker.chunk_document(
       content=doc.content,
       chunk_size=1000,  # Compatible with RAG context windows
       overlap=200       # Ensure context continuity
   )
   ```

3. **Batch Embedding & Insert**
   ```python
   # Group documents into batches
   batch_size = 50
   
   for batch in batched(documents, batch_size):
       for doc in batch:
           # Extract metadata
           metadata = extract_metadata_from_document(doc)
           
           # Chunk document
           chunks = DocumentChunker.chunk_document(doc.content)
           
           # Insert with metadata
           await vector_service.insert_document_embeddings(
               doc_id=doc.id,
               chunks=chunks,
               metadata=metadata  # ✅ METADATA INCLUDED
           )
   ```

4. **Progress Tracking**
   ```python
   print(f"Populating vector DB with {len(documents)} documents...")
   
   for i, doc in enumerate(documents, 1):
       # ... insert logic ...
       
       if i % 10 == 0:
           print(f"  Processed {i}/{len(documents)} documents...")
   ```

**Output:**
- Vector DB populated with document chunks + embeddings + metadata
- Checkpoint saved for resumability
- Metrics report

---

### Schema Updates

**File:** `src/services/vector_service.py`

**Add to `create_schema` method:**
```python
async def create_schema(self):
    """Create pgvector extension and required tables"""
    
    async with self.pool.acquire() as conn:
        # ... existing table creation ...
        
        # Add GIN index for JSONB metadata
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS document_embeddings_metadata_idx 
            ON document_embeddings 
            USING gin (metadata jsonb_path_ops);
        """)
        
        # Add indexes on commonly filtered metadata fields
        # These enable fast WHERE metadata->>'field' = 'value' queries
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS document_embeddings_department_idx 
            ON document_embeddings ((metadata->>'department'));
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS document_embeddings_doc_type_idx 
            ON document_embeddings ((metadata->>'document_type'));
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS document_embeddings_process_category_idx 
            ON document_embeddings ((metadata->>'process_category'));
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS document_embeddings_item_type_idx 
            ON document_embeddings ((metadata->>'item_type'));
        """)
        
        logger.info("Metadata indexes created successfully")
```

---

### Private-GPT Compatibility Layer

**Option 1: Export to JSON for Private-GPT Ingestion**

```python
def export_for_private_gpt(documents, output_path: Path):
    """
    Export enriched documents in format suitable for private-gpt ingestion
    """
    
    export_data = []
    
    for doc in documents:
        metadata = extract_metadata_from_document(doc)
        
        # Add required fields for private-gpt
        metadata['created_at'] = datetime.now().isoformat()
        metadata['doc_id'] = doc.id
        
        # Exclude fields that shouldn't be sent to LLM
        excluded_llm_keys = [
            'source_path',  # Don't expose raw paths
            'doc_id',       # Internal ID
            'created_at'    # Not relevant to content
        ]
        
        # Exclude fields from embedding
        excluded_embed_keys = ['doc_id']
        
        export_data.append({
            'text': doc.content,
            'metadata': metadata,
            'excluded_llm_metadata_keys': excluded_llm_keys,
            'excluded_embed_metadata_keys': excluded_embed_keys
        })
    
    # Save as JSON
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(export_data, f, indent=2, ensure_ascii=False)
    
    print(f"Exported {len(export_data)} documents to {output_path}")
```

**Option 2: Direct PostgreSQL Table Mapping**

```python
# Configure private-gpt to use our PostgreSQL database
# settings.yaml in private-gpt:

postgres:
  host: ${PGVECTOR_HOST}
  port: ${PGVECTOR_PORT}
  database: ${PGVECTOR_DATABASE}
  user: ${PGVECTOR_USERNAME}
  password: ${PGVECTOR_PASSWORD}
  table_name: "document_embeddings"  # Must match our table

vectorstore:
  database: "postgres"
```

---

## Implementation Plan

### Phase 1: Schema Updates (30 minutes)

**Files to modify:**
- `src/services/vector_service.py`

**Changes:**
1. Add metadata indexes to `create_schema()` method
2. Test schema creation

### Phase 2: Metadata Extraction (1 hour)

**New file:** `src/utils/metadata_extractor.py`

```python
"""
Metadata Extraction Utilities
Extract enrichment metadata from documents for vector DB storage
"""

def extract_metadata_from_document(doc) -> dict:
    """Extract all relevant metadata from a document"""
    # Implementation as shown above
    pass

def extract_metadata_batch(documents) -> list[dict]:
    """Extract metadata from multiple documents"""
    pass
```

### Phase 3: New Pipeline Phase (2 hours)

**New file:** `src/pipeline/phase_06_vector_population.py`

```python
"""
Phase 06: Vector Database Population
- Extract enrichment metadata from documents
- Chunk documents for embedding
- Generate embeddings
- Insert into PostgreSQL with metadata
- Compatible with private-gpt RAG retrieval
"""

async def run_vector_population(
    output_directory: str,
    batch_size: int = 50,
    force_rerun: bool = False
):
    # Implementation
    pass
```

### Phase 4: Export Utilities (1 hour)

**New file:** `src/utils/rag_export.py`

```python
"""
RAG System Export Utilities
Export enriched documents for private-gpt ingestion
"""

def export_for_private_gpt_json(documents, output_path):
    """Export as JSON for ingestion"""
    pass

def export_for_private_gpt_llamaindex(documents, output_path):
    """Export as LlamaIndex Documents"""
    pass
```

### Phase 5: Testing & Validation (2 hours)

**Test cases:**
1. Vector DB population with metadata
2. Metadata filtering queries
3. Export format validation
4. Private-GPT ingestion test

---

## Metadata Field Mapping

### From doc_analysis → To private-gpt

| Source (doc_analysis) | Target (private-gpt) | Type | Notes |
|---------------------|-------------------|------|-------|
| `doc.id` | `doc_id` | string | Unique identifier |
| `doc.filename` | `file_name` | string | Original filename |
| `doc.file_type` | `file_type` | string | Extension without dot |
| `doc.path` | `source_path` | string | Full path |
| N/A | `source_type` | string | Always "local" |
| `doc.department` | `department` | string | From baseline/LLM |
| `doc.doc_type` | `document_type` | string | From baseline/LLM |
| `entity[type=process_category]` | `process_category` | string | From enrichment |
| `entity[type=item_type]` | `item_type` | string | From enrichment |
| `entity[type=status]` | `status` | string | From enrichment |
| `entity[type=priority]` | `priority` | string | From enrichment |
| `doc.created_at` | `created_at` | timestamp | Document creation |

### Additional Fields to Consider

| Field | Source | Purpose |
|-------|--------|---------|
| `revision` | From filename pattern | Document version tracking |
| `approval_status` | From entities | Workflow state |
| `author` | From entities | Document author |
| `reviewer` | From entities | Document reviewer |
| `effective_date` | From entities | When doc takes effect |
| `tags` | From entities | Freeform categorization |

---

## Configuration Updates

### config.yaml

```yaml
# Add vector population config
pipeline:
  # ... existing configs ...
  
  vector_population:
    enabled: true
    batch_size: 50  # Documents per batch
    chunk_size: 1000  # Characters per chunk
    chunk_overlap: 200  # Overlap between chunks
    metadata_fields:  # Fields to include in metadata
      - department
      - document_type
      - process_category
      - item_type
      - status
      - priority
      - revision
      - author
      - reviewer
    
  rag_export:
    enabled: true
    format: "json"  # json | llamaindex | both
    output_file: "rag_documents.json"
    private_gpt_compatible: true
```

---

## Usage Examples

### After Implementation

**1. Run full pipeline with vector population:**
```bash
python scripts/run_pipeline.py --phase 06
```

**2. Query vector DB with metadata filters:**
```python
from src.services.vector_service import PgVectorService

vector_service = PgVectorService()
await vector_service.initialize()

# Search with metadata filters
results = await vector_service.search_similar(
    query="inspection procedures",
    top_k=10,
    metadata_filter={
        'department': 'Engineering',
        'process_category': 'Quality Assurance',
        'item_type': 'Procedure'
    }
)
```

**3. Export for private-gpt:**
```bash
python scripts/export_for_rag.py \
    --input reports/documents_enriched.json \
    --output private_gpt_ingest/documents.json \
    --format json
```

**4. Ingest into private-gpt:**
```bash
cd C:\Users\Gavin\Desktop\AI\NA-GPT\private-gpt(Lang)

# Ingest the exported documents
python -m private_gpt.scripts.ingest_documents \
    --path ../doc_analysis/private_gpt_ingest/documents.json
```

---

## Success Metrics

### Phase 06 Implementation

✅ **Vector DB populated:**
- All enriched documents have embeddings in PostgreSQL
- Metadata properly structured and indexed
- Searchable by department, category, type, etc.

✅ **Metadata completeness:**
- >95% of documents have department field
- >80% of documents have process_category
- >70% of documents have item_type

✅ **Performance:**
- Metadata-filtered queries return in <100ms
- Embedding generation completes in <5 minutes for 1000 docs
- Export to RAG format completes in <1 minute

✅ **RAG Compatibility:**
- Exported documents successfully ingest into private-gpt
- Metadata filters work in private-gpt queries
- Retrieval returns relevant, filtered results

---

## Next Steps

1. ✅ Review this analysis
2. ⏭️ Implement Phase 1: Schema updates
3. ⏭️ Implement Phase 2: Metadata extraction
4. ⏭️ Implement Phase 3: Phase_06 pipeline
5. ⏭️ Implement Phase 4: Export utilities
6. ⏭️ Test end-to-end: doc_analysis → vector DB → private-gpt
7. ⏭️ Document usage for team

---

## Questions to Resolve

1. **Which metadata fields are highest priority for filtering?**
   - Department, process_category, item_type?
   - Any others critical for your RAG use case?

2. **Export format preference?**
   - JSON for ingestion?
   - Direct PostgreSQL connection?
   - Both?

3. **Chunking strategy?**
   - 1000 char chunks with 200 overlap (current)?
   - Different size for better retrieval?

4. **Reprocessing strategy?**
   - Skip documents already in vector DB?
   - Force reprocess all?
   - Delta updates only?

---

**Ready to proceed with implementation?** The analysis is complete and the solution path is clear.

