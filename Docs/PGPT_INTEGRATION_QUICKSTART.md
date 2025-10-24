# PGPT Integration Quick Start Guide
**Date:** October 22, 2025  
**Purpose:** Quick reference for using the private-gpt vector database integration

---

## 🚀 Quick Start

### Step 1: Setup PostgreSQL Database

```bash
# Ensure PostgreSQL is running
# Default connection: localhost:5432
# Database: document_analysis

# Install pgvector extension (if not already done)
psql -U postgres -d document_analysis -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

### Step 2: Run Phase 06 - Vector Population

```bash
# Basic usage (with defaults: 1000 char chunks, 200 overlap)
python src/pipeline/phase_06_vector_population.py \
    --output-directory reports

# Custom chunking
python src/pipeline/phase_06_vector_population.py \
    --output-directory reports \
    --chunk-size 1200 \
    --chunk-overlap 240

# Force rerun (if you've updated documents)
python src/pipeline/phase_06_vector_population.py \
    --output-directory reports \
    --force
```

### Step 3: Validate Integration

```bash
# Run all validation tests
python scripts/validate_pgpt_integration.py --test all

# Run specific test
python scripts/validate_pgpt_integration.py --test query
```

### Step 4: Test Queries

```bash
# Test querying the populated database
python src/pipeline/phase_06_vector_population.py \
    --output-directory reports \
    --test
```

---

## 📊 What Gets Created

### Database Tables

1. **`data_embeddings`** (PGPT-compatible)
   - Stores chunk embeddings with enrichment metadata
   - Compatible with private-gpt retrieval
   - Includes: department, process_category, item_type, location_campus

2. **`data_docstore`** (PGPT-compatible)
   - Stores original document data (if needed)

3. **`data_indexstore`** (PGPT-compatible)
   - Stores index configuration (if needed)

4. **`pipeline_enrichment`** (New)
   - Stores detailed enrichment metadata
   - Includes confidence scores, extraction methods
   - Used for pipeline management

---

## 🔍 Query Examples

### Python (in your private-gpt app)

```python
from src.services.vector_service import PgVectorService

# Initialize service
vector_service = PgVectorService(
    host='localhost',
    port=5432,
    database='document_analysis',
    user='postgres',
    password='password'
)

await vector_service.initialize()

# Basic query
results = await vector_service.search_pgpt_embeddings(
    query="inspection procedures",
    top_k=10
)

# Filtered query by department
results = await vector_service.search_pgpt_embeddings(
    query="safety requirements",
    top_k=10,
    metadata_filter={'department': 'Engineering'}
)

# Filtered query by multiple fields
results = await vector_service.search_pgpt_embeddings(
    query="quality assurance",
    top_k=10,
    metadata_filter={
        'department': 'Engineering',
        'process_category': 'Quality Assurance',
        'location_campus': 'Building 5'
    }
)

# Display results
for result in results:
    print(f"Doc: {result['document_id']}")
    print(f"Similarity: {result['similarity']:.3f}")
    print(f"Department: {result['metadata'].get('department')}")
    print(f"Category: {result['metadata'].get('process_category')}")
    print()
```

### SQL (direct PostgreSQL queries)

```sql
-- View all documents with enrichment metadata
SELECT 
    document_id,
    metadata_->>'raw_document_title' as title,
    metadata_->>'department' as department,
    metadata_->>'process_category' as category,
    metadata_->>'item_type' as item_type,
    metadata_->>'location_campus' as location
FROM data_embeddings
WHERE document_id IS NOT NULL
GROUP BY document_id, metadata_
LIMIT 10;

-- Filter by department
SELECT 
    document_id,
    metadata_->>'raw_document_title' as title,
    COUNT(*) as chunk_count
FROM data_embeddings
WHERE metadata_->>'department' = 'Engineering'
GROUP BY document_id, metadata_
ORDER BY chunk_count DESC;

-- Find documents by process category
SELECT DISTINCT
    metadata_->>'raw_document_title' as title,
    metadata_->>'process_category' as category,
    metadata_->>'item_type' as type
FROM data_embeddings
WHERE metadata_->>'process_category' IS NOT NULL
ORDER BY category;

-- Vector similarity search with filters
SELECT 
    document_id,
    metadata_->>'raw_document_title' as title,
    1 - (embedding <=> '[0.1, 0.2, ...]'::vector) as similarity
FROM data_embeddings
WHERE metadata_->>'department' = 'Engineering'
  AND metadata_->>'process_category' = 'Quality Assurance'
ORDER BY embedding <=> '[0.1, 0.2, ...]'::vector
LIMIT 10;
```

---

## 📈 Checking Statistics

### Python

```python
from src.services.vector_service import PgVectorService

vector_service = PgVectorService(...)
await vector_service.initialize()

stats = await vector_service.get_statistics()
print(f"Total embeddings: {stats['total_embeddings']}")
print(f"Total documents: {stats['total_documents']}")
print(f"Database size: {stats['table_size']}")
```

### SQL

```sql
-- Overall statistics
SELECT 
    COUNT(*) as total_embeddings,
    COUNT(DISTINCT document_id) as total_documents,
    pg_size_pretty(pg_total_relation_size('data_embeddings')) as table_size
FROM data_embeddings;

-- Enrichment coverage
SELECT 
    COUNT(CASE WHEN metadata_->>'department' IS NOT NULL THEN 1 END) as has_department,
    COUNT(CASE WHEN metadata_->>'process_category' IS NOT NULL THEN 1 END) as has_category,
    COUNT(CASE WHEN metadata_->>'item_type' IS NOT NULL THEN 1 END) as has_item_type,
    COUNT(CASE WHEN metadata_->>'location_campus' IS NOT NULL THEN 1 END) as has_location,
    COUNT(DISTINCT document_id) as total_docs
FROM data_embeddings;

-- Documents per department
SELECT 
    metadata_->>'department' as department,
    COUNT(DISTINCT document_id) as doc_count
FROM data_embeddings
WHERE metadata_->>'department' IS NOT NULL
GROUP BY metadata_->>'department'
ORDER BY doc_count DESC;
```

---

## 🛠️ Troubleshooting

### Issue: No embeddings found

**Check:**
1. Did Phase 06 complete successfully?
2. Are documents in the checkpoint?
3. Is PostgreSQL running?

```bash
# Check if tables exist
psql -U postgres -d document_analysis -c "\dt data_*"

# Check row counts
psql -U postgres -d document_analysis -c "SELECT COUNT(*) FROM data_embeddings;"
```

### Issue: Metadata fields missing

**Check:**
1. Did documents go through enrichment phases (03, 04)?
2. Are entities extracted properly?

```sql
-- Check metadata fields
SELECT 
    COUNT(CASE WHEN metadata_->>'department' IS NULL THEN 1 END) as missing_dept,
    COUNT(CASE WHEN metadata_->>'process_category' IS NULL THEN 1 END) as missing_category,
    COUNT(*) as total
FROM data_embeddings;
```

### Issue: Slow queries

**Solutions:**
1. Ensure indexes are created (Phase 06 does this automatically)
2. Check index usage:

```sql
-- Check if indexes are being used
EXPLAIN ANALYZE
SELECT * FROM data_embeddings
WHERE metadata_->>'department' = 'Engineering'
ORDER BY embedding <=> '[...]'::vector
LIMIT 10;
```

---

## 🔧 Configuration

### Adjust Chunking (config.yaml)

```yaml
pipeline:
  vector_population:
    # Smaller chunks for precise retrieval
    chunk_size: 800
    chunk_overlap: 160
    
    # Larger chunks for context
    chunk_size: 1500
    chunk_overlap: 300
```

### Change Embedding Model

```yaml
vector_db:
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"  # Fast, 384 dim
  # or
  embedding_model: "sentence-transformers/all-mpnet-base-v2"  # Better quality, 768 dim
```

---

## 📝 Metadata Fields Reference

### Standard Fields (Always Present)

- `raw_document_title`: Original filename
- `raw_document_type`: File extension (pdf, docx, etc.)
- `doc_id`: Unique document identifier
- `document_id`: Same as doc_id
- `ref_doc_id`: Reference to parent document
- `partition_id`: Unique chunk identifier
- `chunking_strategy`: How document was chunked

### Enrichment Fields (If Available)

- `department`: Document's department
- `process_category`: Process category classification
- `item_type`: Document type (Procedure, Work Instruction, etc.)
- `location_campus`: Applicable location or campus
- `document_type`: High-level document type
- `document_subtype`: Specific subtype
- `revision`: Document revision
- `status`: Document status
- `priority`: Document priority

### Chunk Metadata

- `start_char_partition`: Start character index
- `end_char_partition`: End character index
- `entities`: List of entities in chunk (text + label)

---

## 🎯 Integration with Private-GPT

### Update private-gpt settings.yaml

```yaml
vectorstore:
  database: postgres

postgres:
  host: localhost
  port: 5432
  database: document_analysis
  user: postgres
  password: password
  schema_name: public
```

### Query from private-gpt

```python
# In your private-gpt setup
from private_gpt.server.chat.chat_service import ChatService

# Query with filters
response = chat_service.chat(
    message="What are the inspection procedures?",
    context_filter={
        "metadata_filter": {
            "department": "Engineering",
            "process_category": "Quality Assurance"
        }
    }
)
```

---

## 📚 Next Steps

1. **Run Phase 06** to populate the vector database
2. **Validate** using the validation script
3. **Test queries** with your use cases
4. **Integrate** with private-gpt application
5. **Monitor** retrieval quality and adjust chunking if needed

---

## 🆘 Support

- Review `Docs/PGPT_INTEGRATION_DESIGN.md` for architecture details
- Review `Docs/VECTOR_DB_INTEGRATION_ANALYSIS.md` for technical analysis
- Check `reports/06_vector_population_metrics.txt` for phase statistics
- Run validation tests: `python scripts/validate_pgpt_integration.py`

---

**Ready for production RAG retrieval! 🚀**

