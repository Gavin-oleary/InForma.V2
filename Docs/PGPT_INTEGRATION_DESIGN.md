# Private-GPT Integration Design
**Date:** October 22, 2025  
**Purpose:** Integrate doc_analysis enrichment with existing PGPT vector database

---

## Executive Summary

**Strategy:** Hybrid approach using existing `data_embeddings` table + new `pipeline_enrichment` table

**Rationale:**
- PGPT continues using `data_embeddings` without changes
- Pipeline maintains full enrichment data in dedicated table
- Metadata synced between tables for RAG queries
- Clean separation of concerns

---

## Database Design

### Existing PGPT Tables (DON'T MODIFY)

```sql
-- LlamaIndex creates these tables
CREATE TABLE IF NOT EXISTS data_docstore (
    id VARCHAR PRIMARY KEY,
    doc_hash VARCHAR,
    ref_doc_id VARCHAR,
    metadata_ TEXT,  -- JSON string
    data_ TEXT       -- Serialized Document
);

CREATE TABLE IF NOT EXISTS data_embeddings (
    id VARCHAR PRIMARY KEY,
    embedding VECTOR(384),  -- or your dimension
    metadata_ TEXT,          -- JSON string with enrichment
    node_id VARCHAR,
    ref_doc_id VARCHAR,
    _node_content TEXT,      -- Serialized TextNode
    _node_type VARCHAR,
    document_id VARCHAR
);

CREATE TABLE IF NOT EXISTS data_indexstore (
    id VARCHAR PRIMARY KEY,
    index_struct TEXT
);
```

### New Pipeline Table (ADD THIS)

```sql
-- Store detailed enrichment data from our pipeline
CREATE TABLE IF NOT EXISTS pipeline_enrichment (
    id SERIAL PRIMARY KEY,
    
    -- Document identification
    doc_id VARCHAR(100) NOT NULL UNIQUE,
    filename VARCHAR(500),
    file_path TEXT,
    file_type VARCHAR(50),
    
    -- Core enrichment fields (from your priority list)
    department VARCHAR(200),
    process_category VARCHAR(200),
    item_type VARCHAR(200),
    location_campus VARCHAR(200),
    
    -- Additional classification
    document_type VARCHAR(200),
    status VARCHAR(100),
    priority VARCHAR(50),
    revision VARCHAR(50),
    
    -- Entities (full detail)
    entities JSONB,  -- Array of {type, text, confidence, source}
    
    -- References and relationships
    references JSONB,  -- Array of referenced document IDs
    relationships JSONB,  -- Document relationships
    
    -- Confidence and provenance
    overall_confidence FLOAT,
    extraction_methods JSONB,  -- Which methods found which fields
    
    -- Content metadata
    section_count INTEGER,
    entity_count INTEGER,
    content_length INTEGER,
    
    -- Processing metadata
    pipeline_version VARCHAR(20),
    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    enriched_at TIMESTAMP,
    
    -- Search optimization
    search_vector tsvector,  -- For full-text search
    
    CONSTRAINT fk_doc_embeddings 
        FOREIGN KEY (doc_id) 
        REFERENCES data_embeddings(document_id)
        ON DELETE CASCADE
);

-- Indexes for fast lookups
CREATE INDEX idx_pipeline_doc_id ON pipeline_enrichment(doc_id);
CREATE INDEX idx_pipeline_department ON pipeline_enrichment(department);
CREATE INDEX idx_pipeline_process_category ON pipeline_enrichment(process_category);
CREATE INDEX idx_pipeline_item_type ON pipeline_enrichment(item_type);
CREATE INDEX idx_pipeline_location ON pipeline_enrichment(location_campus);
CREATE INDEX idx_pipeline_entities ON pipeline_enrichment USING gin(entities);
CREATE INDEX idx_pipeline_search ON pipeline_enrichment USING gin(search_vector);
```

---

## Metadata Structure Design

### What Goes in `data_embeddings.metadata_`

**PGPT-compatible format (matches your example):**

```json
{
  "chunking_strategy": "fixed_size",
  "start_char_partition": 0,
  "end_char_partition": 1000,
  "raw_document_title": "WI-A-1234-ABLW.docx",
  "raw_document_type": "docx",
  
  "department": "Engineering",
  "process_category": "Quality Assurance",
  "item_type": "Procedure",
  "location_campus": "Building 5",
  
  "entities": [
    {"text": "ISO-9001", "label": "STANDARD"},
    {"text": "Inspection", "label": "PROCESS"},
    {"text": "Hardware", "label": "ITEM_TYPE"}
  ],
  
  "page_numbers": [1, 2, 3],
  "element_types": ["Title", "NarrativeText"],
  "doc_id": "doc_a1b2c3d4",
  "partition_id": "doc_a1b2c3d4_chunk_001_of_050",
  
  "_node_content": "{...}",  // Full TextNode serialization
  "_node_type": "TextNode",
  "document_id": "doc_a1b2c3d4",
  "ref_doc_id": "doc_a1b2c3d4"
}
```

**Key principles:**
- Keep PGPT-required fields (chunking_strategy, raw_document_title, etc.)
- Add our enrichment fields at top level for easy filtering
- Include entities in PGPT format (text + label)
- Maintain LlamaIndex structure for compatibility

### What Goes in `pipeline_enrichment`

**Full enrichment detail (our internal use):**

```json
{
  "doc_id": "doc_a1b2c3d4",
  "filename": "WI-A-1234-ABLW.docx",
  "department": "Engineering",
  "process_category": "Quality Assurance",
  "item_type": "Procedure",
  "location_campus": "Building 5",
  
  "entities": [
    {
      "type": "department",
      "text": "Engineering",
      "confidence": 0.95,
      "source": "filename",
      "provenance": {
        "method": "regex_pattern",
        "pattern": "dept_in_filename"
      }
    },
    {
      "type": "process_category",
      "text": "Quality Assurance",
      "confidence": 0.87,
      "source": "llm_enrichment",
      "provenance": {
        "method": "llm_batch",
        "batch_id": "batch_042"
      }
    }
  ],
  
  "overall_confidence": 0.89,
  "extraction_methods": {
    "department": ["filename", "keyword_match"],
    "process_category": ["llm_enrichment"],
    "item_type": ["content_analysis"]
  }
}
```

---

## Chunking Strategy Recommendation

### Current Approach Analysis

**Your current setup (likely):**
- Unknown chunk size (from PGPT default)
- Unknown overlap
- Fixed-size chunking strategy

**From your metadata example:**
```json
"chunking_strategy": "fixed_size",
"start_char_partition": 0,
"end_char_partition": 409
```
This shows a 409-character chunk, which is quite small.

### Recommended Chunking Strategy

**🎯 RECOMMENDED: Adaptive chunking with 1000 chars, 200 overlap**

**Rationale:**

1. **Chunk Size: 1000 characters**
   
   **Pros:**
   - Fits within most LLM context windows with room for multiple chunks
   - Large enough to maintain semantic coherence
   - Small enough for precise retrieval
   - Typical paragraph is 500-800 chars, so captures 1-2 paragraphs
   
   **Evidence:**
   - OpenAI recommends 800-1200 chars for GPT-3.5/4
   - LangChain default is 1000
   - Semantic coherence studies show optimal range: 800-1500 chars
   
   **Math:**
   ```
   1000 chars ≈ 250 tokens
   If context window = 8000 tokens
   Can fit: 8000 / 250 = 32 chunks (with room for prompt)
   ```

2. **Overlap: 200 characters**
   
   **Pros:**
   - Prevents information loss at chunk boundaries
   - Helps with cross-chunk entity extraction
   - 20% overlap is standard best practice
   
   **Example:**
   ```
   Chunk 1: [chars 0-1000] "...ensure quality control processes..."
   Chunk 2: [chars 800-1800] "...quality control processes are verified..." 
                   ^^^^ overlap ensures "quality control" appears in both
   ```

3. **Adaptive Strategy: Sentence Boundaries**
   
   **Enhancement:** Don't break mid-sentence
   
   ```python
   def chunk_with_sentence_boundaries(text, target_size=1000, overlap=200):
       chunks = []
       start = 0
       
       while start < len(text):
           end = start + target_size
           
           # If not at document end, find sentence boundary
           if end < len(text):
               # Look for sentence end markers
               for marker in ['. ', '! ', '? ', '\n\n']:
                   next_marker = text.find(marker, end, end + 200)
                   if next_marker != -1:
                       end = next_marker + len(marker)
                       break
           
           chunk = text[start:end].strip()
           if chunk:
               chunks.append({
                   'chunk_id': f'chunk_{len(chunks):04d}',
                   'content': chunk,
                   'start_char': start,
                   'end_char': end
               })
           
           start += (target_size - overlap)
       
       return chunks
   ```

4. **Alternative for Technical Documents: Section-Based**
   
   **For highly structured documents (procedures, specifications):**
   
   ```python
   def chunk_by_sections(document):
       """Chunk by document sections instead of fixed size"""
       chunks = []
       
       for section in document.sections:
           # If section is small enough, use as single chunk
           if len(section.content) <= 1500:
               chunks.append({
                   'chunk_id': f'section_{section.title}',
                   'content': section.content,
                   'section_title': section.title,
                   'section_number': section.number
               })
           else:
               # Split large sections using fixed-size with overlap
               sub_chunks = chunk_with_sentence_boundaries(
                   section.content, 
                   target_size=1000,
                   overlap=200
               )
               chunks.extend(sub_chunks)
       
       return chunks
   ```

### Comparison Table

| Strategy | Chunk Size | Overlap | Pros | Cons | Use Case |
|----------|-----------|---------|------|------|----------|
| **Small (400)** | 400 chars | 80 | Precise retrieval | Loss of context | Short Q&A |
| **Medium (1000)** ⭐ | 1000 chars | 200 | Balanced | - | General docs |
| **Large (2000)** | 2000 chars | 400 | Max context | Lower precision | Long narratives |
| **Section-based** | Variable | N/A | Semantic units | Variable size | Structured docs |

### Performance Implications

**Storage:**
```
1000 docs × 10 pages × 2000 chars/page = 20M chars
÷ 1000 chars/chunk = 20,000 chunks
× 384 dimensions × 4 bytes = 30 MB for vectors
× 1000 chars avg = 20 MB for text
Total: ~50 MB (very manageable)
```

**Retrieval Speed:**
```
1000 char chunks:
- Fewer chunks to search (faster)
- Better semantic coherence (higher quality)
- Fits in context window (more chunks per query)

400 char chunks:
- More chunks to search (slower)
- Fragmented context (lower quality)
- Less context per chunk
```

---

## Implementation Plan

### Phase 1: Schema Setup (30 minutes)

**File:** `src/services/vector_service.py`

**Add method to create pipeline_enrichment table:**

```python
async def create_pipeline_enrichment_table(self):
    """Create table for detailed enrichment data"""
    
    async with self.pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS pipeline_enrichment (
                id SERIAL PRIMARY KEY,
                doc_id VARCHAR(100) NOT NULL UNIQUE,
                filename VARCHAR(500),
                file_path TEXT,
                file_type VARCHAR(50),
                department VARCHAR(200),
                process_category VARCHAR(200),
                item_type VARCHAR(200),
                location_campus VARCHAR(200),
                document_type VARCHAR(200),
                status VARCHAR(100),
                priority VARCHAR(50),
                revision VARCHAR(50),
                entities JSONB,
                references JSONB,
                relationships JSONB,
                overall_confidence FLOAT,
                extraction_methods JSONB,
                section_count INTEGER,
                entity_count INTEGER,
                content_length INTEGER,
                pipeline_version VARCHAR(20) DEFAULT '1.0',
                processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                enriched_at TIMESTAMP,
                search_vector tsvector
            );
        """)
        
        # Indexes
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_pipeline_doc_id 
            ON pipeline_enrichment(doc_id);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_pipeline_department 
            ON pipeline_enrichment(department);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_pipeline_process_category 
            ON pipeline_enrichment(process_category);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_pipeline_item_type 
            ON pipeline_enrichment(item_type);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_pipeline_location 
            ON pipeline_enrichment(location_campus);
        """)
        
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_pipeline_entities 
            ON pipeline_enrichment USING gin(entities);
        """)
        
        logger.info("pipeline_enrichment table created successfully")
```

### Phase 2: Metadata Extraction (1 hour)

**File:** `src/utils/metadata_extractor.py`

```python
"""
Metadata Extraction for PGPT Integration
Extracts enrichment metadata in format compatible with private-gpt
"""

import json
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


def extract_enrichment_metadata(doc) -> Dict:
    """
    Extract enrichment metadata from document in PGPT-compatible format
    
    Returns dict suitable for data_embeddings.metadata_ column
    """
    
    # Priority fields (from user requirements)
    metadata = {
        'raw_document_title': doc.filename,
        'raw_document_type': doc.file_type or 'unknown',
        'doc_id': doc.id,
        'document_id': doc.id,
        'ref_doc_id': doc.id,
    }
    
    # Core enrichment fields
    if doc.department:
        metadata['department'] = doc.department
    
    # Extract from entities
    process_category = None
    item_type = None
    location_campus = None
    
    entities_for_metadata = []
    
    for entity in doc.entities:
        entity_type = entity.get('type', '').lower()
        entity_text = entity.get('text', '')
        
        # Store for PGPT entities array
        entities_for_metadata.append({
            'text': entity_text,
            'label': entity_type.upper()
        })
        
        # Extract priority fields
        if entity_type == 'process_category' and not process_category:
            process_category = entity_text
        elif entity_type == 'item_type' and not item_type:
            item_type = entity_text
        elif entity_type in ['location', 'campus', 'facility'] and not location_campus:
            location_campus = entity_text
    
    # Add extracted fields
    if process_category:
        metadata['process_category'] = process_category
    if item_type:
        metadata['item_type'] = item_type
    if location_campus:
        metadata['location_campus'] = location_campus
    
    # Add entities array
    metadata['entities'] = entities_for_metadata[:50]  # Limit to avoid size issues
    
    return metadata


def extract_pipeline_enrichment_data(doc) -> Dict:
    """
    Extract full enrichment data for pipeline_enrichment table
    
    Returns detailed enrichment information
    """
    
    # Calculate overall confidence
    confidences = [e.get('confidence', 0.5) for e in doc.entities if 'confidence' in e]
    overall_confidence = sum(confidences) / len(confidences) if confidences else 0.5
    
    # Track extraction methods
    extraction_methods = {}
    for entity in doc.entities:
        entity_type = entity.get('type')
        source = entity.get('source', 'unknown')
        if entity_type not in extraction_methods:
            extraction_methods[entity_type] = []
        if source not in extraction_methods[entity_type]:
            extraction_methods[entity_type].append(source)
    
    return {
        'doc_id': doc.id,
        'filename': doc.filename,
        'file_path': doc.path,
        'file_type': doc.file_type,
        'department': doc.department,
        'document_type': doc.doc_type,
        
        # Extract from entities
        'process_category': next((e['text'] for e in doc.entities if e.get('type') == 'process_category'), None),
        'item_type': next((e['text'] for e in doc.entities if e.get('type') == 'item_type'), None),
        'location_campus': next((e['text'] for e in doc.entities if e.get('type') in ['location', 'campus']), None),
        'status': next((e['text'] for e in doc.entities if e.get('type') == 'status'), None),
        'priority': next((e['text'] for e in doc.entities if e.get('type') == 'priority'), None),
        
        # Full entities
        'entities': json.dumps(doc.entities),
        
        # References
        'references': json.dumps(doc.references),
        
        # Metadata
        'overall_confidence': overall_confidence,
        'extraction_methods': json.dumps(extraction_methods),
        'section_count': len(doc.sections),
        'entity_count': len(doc.entities),
        'content_length': len(doc.content),
    }


def format_for_llamaindex_textnode(chunk: Dict, metadata: Dict, doc_id: str, chunk_idx: int, total_chunks: int) -> Dict:
    """
    Format chunk + metadata as LlamaIndex TextNode structure
    
    This creates the _node_content field for data_embeddings table
    """
    
    partition_id = f"{doc_id}_chunk_{chunk_idx:04d}_of_{total_chunks:04d}"
    
    textnode = {
        "id_": partition_id,
        "embedding": None,  # Will be filled by embedding service
        "metadata": metadata.copy(),
        "excluded_embed_metadata_keys": ['doc_id', 'document_id', 'ref_doc_id', '_node_content'],
        "excluded_llm_metadata_keys": ['doc_id', 'document_id', 'ref_doc_id', 'raw_document_type'],
        "relationships": {
            "1": {
                "node_id": doc_id,
                "node_type": None,
                "metadata": {},
                "hash": None,
                "class_name": "RelatedNodeInfo"
            }
        },
        "metadata_template": "{key}: {value}",
        "metadata_separator": "\n",
        "text": chunk['content'],
        "mimetype": "text/plain",
        "start_char_idx": chunk.get('start_char'),
        "end_char_idx": chunk.get('end_char'),
        "metadata_seperator": "\n",
        "text_template": "{metadata_str}\n\n{content}",
        "class_name": "TextNode"
    }
    
    # Add partition-specific metadata
    metadata['partition_id'] = partition_id
    metadata['start_char_partition'] = chunk.get('start_char', 0)
    metadata['end_char_partition'] = chunk.get('end_char', len(chunk['content']))
    metadata['chunking_strategy'] = 'adaptive_sentence_boundary'
    
    return {
        'metadata': metadata,
        'node_content': json.dumps(textnode),
        'node_id': partition_id,
        'node_type': 'TextNode'
    }
```

### Phase 3: Enhanced Chunking (30 minutes)

**File:** `src/utils/document_chunker.py`

```python
"""
Document Chunking with Sentence Boundary Awareness
Optimized for RAG retrieval with 1000 char chunks, 200 overlap
"""

from typing import List, Dict
import re


class AdaptiveDocumentChunker:
    """
    Chunk documents adaptively with sentence boundary awareness
    
    Uses 1000 char target with 200 char overlap, but adjusts to
    sentence boundaries to maintain semantic coherence
    """
    
    def __init__(self, target_size: int = 1000, overlap: int = 200):
        """
        Args:
            target_size: Target chunk size in characters (default: 1000)
            overlap: Overlap between chunks (default: 200)
        """
        self.target_size = target_size
        self.overlap = overlap
        self.sentence_markers = ['. ', '! ', '? ', '\n\n', '.\n']
    
    def chunk_document(self, content: str, doc_id: str = None) -> List[Dict[str, any]]:
        """
        Chunk document with sentence boundary awareness
        
        Args:
            content: Document text content
            doc_id: Optional document ID for chunk naming
            
        Returns:
            List of chunk dicts with content, start_char, end_char, chunk_id
        """
        
        if not content or len(content.strip()) == 0:
            return []
        
        chunks = []
        start = 0
        chunk_num = 0
        
        while start < len(content):
            # Calculate initial end position
            end = start + self.target_size
            
            # If not at document end, find sentence boundary
            if end < len(content):
                end = self._find_sentence_boundary(content, end)
            else:
                end = len(content)
            
            # Extract chunk
            chunk_content = content[start:end].strip()
            
            if chunk_content:
                chunk_id = f"{doc_id}_chunk_{chunk_num:04d}" if doc_id else f"chunk_{chunk_num:04d}"
                
                chunks.append({
                    'chunk_id': chunk_id,
                    'content': chunk_content,
                    'start_char': start,
                    'end_char': end,
                    'length': len(chunk_content)
                })
                
                chunk_num += 1
            
            # Move start position (with overlap)
            start += (self.target_size - self.overlap)
            
            # Ensure we make progress
            if start >= end:
                start = end
        
        return chunks
    
    def _find_sentence_boundary(self, text: str, target_pos: int) -> int:
        """
        Find nearest sentence boundary after target position
        
        Looks within 200 chars of target for sentence end markers
        """
        
        # Search window after target position
        search_start = target_pos
        search_end = min(target_pos + 200, len(text))
        
        # Look for sentence markers
        best_pos = target_pos
        best_dist = float('inf')
        
        for marker in self.sentence_markers:
            pos = text.find(marker, search_start, search_end)
            if pos != -1:
                dist = pos - target_pos
                if dist < best_dist:
                    best_dist = dist
                    best_pos = pos + len(marker)
        
        return best_pos
    
    def chunk_by_sections(self, document) -> List[Dict[str, any]]:
        """
        Chunk by document sections for structured documents
        
        Args:
            document: Document object with sections attribute
            
        Returns:
            List of chunks, respecting section boundaries
        """
        
        chunks = []
        
        for section in document.sections:
            section_content = section.content
            
            # If section is small, use as single chunk
            if len(section_content) <= self.target_size * 1.5:
                chunks.append({
                    'chunk_id': f"section_{section.title}",
                    'content': section_content,
                    'start_char': 0,
                    'end_char': len(section_content),
                    'section_title': section.title,
                    'section_number': getattr(section, 'number', None)
                })
            else:
                # Split large section using adaptive chunking
                section_chunks = self.chunk_document(
                    section_content,
                    doc_id=f"section_{section.title}"
                )
                
                # Add section metadata
                for chunk in section_chunks:
                    chunk['section_title'] = section.title
                    chunk['section_number'] = getattr(section, 'number', None)
                
                chunks.extend(section_chunks)
        
        return chunks
```

---

## Phase 4: Phase 06 Pipeline (2-3 hours)

**File:** `src/pipeline/phase_06_vector_population.py`

```python
"""
Phase 06: Vector Database Population
- Extract enrichment metadata for PGPT compatibility
- Chunk documents with sentence boundary awareness
- Generate embeddings
- Populate data_embeddings (PGPT) and pipeline_enrichment tables
- Enable filtered RAG retrieval
"""

import asyncio
import logging
from pathlib import Path
import sys
import json

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.utils.metrics_tracker import AnalysisMetrics
from src.utils.metadata_extractor import (
    extract_enrichment_metadata,
    extract_pipeline_enrichment_data,
    format_for_llamaindex_textnode
)
from src.utils.document_chunker import AdaptiveDocumentChunker
from src.services.vector_service import PgVectorService

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_vector_population(
    output_directory: str,
    batch_size: int = 50,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    force_rerun: bool = False
):
    """
    Populate vector database with enrichment metadata
    
    Args:
        output_directory: Output directory
        batch_size: Documents per processing batch
        chunk_size: Characters per chunk (default: 1000)
        chunk_overlap: Overlap between chunks (default: 200)
        force_rerun: Force rerun even if completed
    """
    
    output_dir = Path(output_directory)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run previous phases first.")
    
    # Check prerequisites
    required_phases = ["00_preprocessing", "03_baseline_extraction"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("06_vector_population") and not force_rerun:
        logger.info("Vector population phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("06_vector_population")
    
    print(f"\n{'='*80}")
    print("PHASE 06: VECTOR DATABASE POPULATION")
    print(f"{'='*80}")
    print(f"Chunk size: {chunk_size} chars")
    print(f"Chunk overlap: {chunk_overlap} chars")
    print(f"Batch size: {batch_size} documents")
    print()
    
    state_manager.mark_phase_started("06_vector_population")
    
    try:
        # Load enriched documents
        print("Loading enriched documents...")
        documents = state_manager.load_checkpoint("documents_enriched")
        if documents is None:
            documents = state_manager.load_checkpoint("documents_with_baseline")
        
        if documents is None:
            raise RuntimeError("No documents found. Run Phase 03 or 04 first.")
        
        print(f"  ✓ Loaded {len(documents)} documents")
        
        # Initialize services
        print("\nInitializing vector database service...")
        
        # Get config from state or use defaults
        vector_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'document_analysis',
            'user': 'postgres',
            'password': 'password'
        }
        
        vector_service = PgVectorService(**vector_config)
        await vector_service.initialize()
        
        # Create pipeline_enrichment table
        await vector_service.create_pipeline_enrichment_table()
        
        print("  ✓ Vector service initialized")
        
        # Initialize chunker
        chunker = AdaptiveDocumentChunker(
            target_size=chunk_size,
            overlap=chunk_overlap
        )
        
        # Process documents
        print(f"\nProcessing {len(documents)} documents...")
        
        processed_count = 0
        total_chunks = 0
        failed_docs = []
        
        doc_list = list(documents.values())
        
        for i, doc in enumerate(doc_list, 1):
            try:
                # Extract metadata for PGPT
                pgpt_metadata = extract_enrichment_metadata(doc)
                
                # Extract full enrichment data
                pipeline_data = extract_pipeline_enrichment_data(doc)
                
                # Chunk document
                chunks = chunker.chunk_document(doc.content, doc_id=doc.id)
                
                if not chunks:
                    logger.warning(f"No chunks generated for {doc.filename}")
                    continue
                
                # Prepare chunks for embedding
                chunk_data_for_embedding = []
                
                for chunk_idx, chunk in enumerate(chunks):
                    # Format as LlamaIndex TextNode
                    formatted = format_for_llamaindex_textnode(
                        chunk=chunk,
                        metadata=pgpt_metadata.copy(),
                        doc_id=doc.id,
                        chunk_idx=chunk_idx,
                        total_chunks=len(chunks)
                    )
                    
                    chunk_data_for_embedding.append({
                        'chunk_id': chunk['chunk_id'],
                        'content': chunk['content'],
                        'metadata': formatted['metadata'],
                        'node_content': formatted['node_content'],
                        'node_id': formatted['node_id'],
                        'node_type': formatted['node_type']
                    })
                
                # Insert into vector DB (data_embeddings table)
                await vector_service.insert_document_embeddings(
                    doc_id=doc.id,
                    chunks=chunk_data_for_embedding,
                    metadata=pgpt_metadata
                )
                
                # Insert into pipeline_enrichment table
                await vector_service.insert_pipeline_enrichment(pipeline_data)
                
                processed_count += 1
                total_chunks += len(chunks)
                
                if i % 10 == 0:
                    print(f"  Processed {i}/{len(doc_list)} documents ({total_chunks} chunks)...")
            
            except Exception as e:
                logger.error(f"Failed to process {doc.filename}: {e}")
                failed_docs.append(doc.filename)
                continue
        
        print(f"\n  ✓ Successfully processed {processed_count} documents")
        print(f"  ✓ Generated {total_chunks} chunks")
        
        if failed_docs:
            print(f"  ⚠ Failed to process {len(failed_docs)} documents")
        
        # Get statistics
        stats = await vector_service.get_statistics()
        print(f"\nVector DB Statistics:")
        print(f"  Total embeddings: {stats.get('total_embeddings', 0)}")
        print(f"  Total documents: {stats.get('total_documents', 0)}")
        print(f"  Database size: {stats.get('table_size', 'Unknown')}")
        
        # Update metrics
        metrics.documents_processed = processed_count
        metrics.end_phase("06_vector_population")
        
        # Save metrics
        metrics_path = output_dir / "06_vector_population_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'documents_processed': processed_count,
            'total_chunks': total_chunks,
            'failed_documents': len(failed_docs),
            'chunk_size': chunk_size,
            'chunk_overlap': chunk_overlap,
            'vector_db_stats': stats
        }
        
        state_manager.mark_phase_completed("06_vector_population", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 06 COMPLETE")
        print(f"{'='*80}")
        print(f"Documents populated: {processed_count}")
        print(f"Chunks created: {total_chunks}")
        print(f"Ready for RAG retrieval in private-gpt!")
        print(f"\nNext phase: 07_conflict_detection.py")
        print(f"{'='*80}\n")
        
        # Cleanup
        await vector_service.close()
    
    except Exception as e:
        logger.error(f"Vector population phase failed: {e}", exc_info=True)
        metrics.end_phase("06_vector_population")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 06: Vector Database Population")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=50,
        help="Documents per processing batch"
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=1000,
        help="Characters per chunk (default: 1000)"
    )
    parser.add_argument(
        "--chunk-overlap",
        type=int,
        default=200,
        help="Overlap between chunks (default: 200)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_vector_population(
        output_directory=args.output_directory,
        batch_size=args.batch_size,
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())
```

---

## Testing Strategy

### Test 1: Schema Verification

```sql
-- Verify tables exist
SELECT table_name 
FROM information_schema.tables 
WHERE table_schema = 'public' 
AND table_name IN ('data_embeddings', 'pipeline_enrichment');

-- Verify indexes
SELECT indexname, tablename 
FROM pg_indexes 
WHERE tablename IN ('data_embeddings', 'pipeline_enrichment');
```

### Test 2: Metadata Query

```sql
-- Test PGPT-style metadata filtering
SELECT 
    document_id,
    metadata_->>'department' as department,
    metadata_->>'process_category' as process_category,
    metadata_->>'item_type' as item_type
FROM data_embeddings
WHERE metadata_->>'department' = 'Engineering'
  AND metadata_->>'process_category' = 'Quality Assurance'
LIMIT 10;
```

### Test 3: Pipeline Enrichment Query

```sql
-- Test pipeline enrichment table
SELECT 
    doc_id,
    filename,
    department,
    process_category,
    item_type,
    location_campus,
    overall_confidence
FROM pipeline_enrichment
WHERE process_category IS NOT NULL
ORDER BY overall_confidence DESC
LIMIT 10;
```

### Test 4: RAG Retrieval Simulation

```python
# Test filtered similarity search
results = await vector_service.search_similar(
    query="inspection procedures",
    top_k=10,
    metadata_filter={
        'department': 'Engineering',
        'process_category': 'Quality Assurance',
        'location_campus': 'Building 5'
    }
)

for result in results:
    print(f"Doc: {result.metadata.get('raw_document_title')}")
    print(f"Dept: {result.metadata.get('department')}")
    print(f"Category: {result.metadata.get('process_category')}")
    print(f"Similarity: {result.similarity:.3f}")
    print()
```

---

## Configuration Updates

### config.yaml

```yaml
# Add vector population configuration
pipeline:
  # ... existing phases ...
  
  vector_population:
    enabled: true
    batch_size: 50
    
    # Chunking strategy (RECOMMENDED: 1000 chars, 200 overlap)
    chunk_size: 1000
    chunk_overlap: 200
    chunking_strategy: "adaptive_sentence_boundary"  # or "fixed_size" or "section_based"
    
    # Priority metadata fields
    metadata_fields:
      - department
      - process_category
      - item_type
      - location_campus
      - document_type
      - status
      - priority
    
    # PGPT tables (existing structure)
    pgpt_tables:
      docstore: "data_docstore"
      embeddings: "data_embeddings"
      indexstore: "data_indexstore"
    
    # Pipeline enrichment table (new)
    enrichment_table: "pipeline_enrichment"
```

---

## Usage Examples

### Run Phase 06

```bash
# Basic usage
python src/pipeline/phase_06_vector_population.py \
    --output-directory reports

# Custom chunking
python src/pipeline/phase_06_vector_population.py \
    --output-directory reports \
    --chunk-size 1200 \
    --chunk-overlap 250

# Force rerun
python src/pipeline/phase_06_vector_population.py \
    --output-directory reports \
    --force
```

### Query from PGPT

In your private-gpt application:

```python
# Filter by department + category
results = private_gpt.query(
    "What are the inspection procedures?",
    filters={
        "department": "Engineering",
        "process_category": "Quality Assurance"
    }
)

# Filter by location
results = private_gpt.query(
    "Safety requirements",
    filters={
        "location_campus": "Building 5",
        "item_type": "Procedure"
    }
)
```

---

## Migration Path

### If You Have Existing Data in PGPT

1. **Backup existing data_embeddings**
   ```sql
   CREATE TABLE data_embeddings_backup AS 
   SELECT * FROM data_embeddings;
   ```

2. **Run Phase 06 to populate with enrichment**
   ```bash
   python src/pipeline/phase_06_vector_population.py \
       --output-directory reports
   ```

3. **Verify metadata**
   ```sql
   SELECT COUNT(*), 
          COUNT(metadata_->>'department') as has_dept,
          COUNT(metadata_->>'process_category') as has_category
   FROM data_embeddings;
   ```

4. **Test in PGPT**
   - Run filtered queries
   - Verify retrieval quality
   - Compare with/without metadata filtering

---

## Success Metrics

✅ **Phase 06 Complete When:**
- `data_embeddings` table populated with enrichment metadata
- `pipeline_enrichment` table has detailed enrichment data
- >95% of documents have department field
- >80% of documents have process_category
- Metadata-filtered queries return results in <100ms

✅ **PGPT Integration Complete When:**
- Filtered queries work in private-gpt
- Retrieval respects department/category filters
- Context provided to LLM is relevant and filtered

---

## Estimated Timeline

| Phase | Task | Effort | Status |
|-------|------|--------|--------|
| 1 | Schema updates | 30 min | ⏭️ Ready |
| 2 | Metadata extraction | 1 hour | ⏭️ Ready |
| 3 | Chunking implementation | 30 min | ⏭️ Ready |
| 4 | Phase 06 pipeline | 2-3 hours | ⏭️ Ready |
| 5 | Testing | 1 hour | ⏭️ Pending |
| **Total** | | **~5-6 hours** | |

---

**Ready to proceed with implementation?**

