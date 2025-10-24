# Re-Run Instructions for Improved Analysis

## What Changed

### 1. **LLM-Based Entity Extraction**
The system now uses Claude/OpenAI to intelligently review each document and apply entities from your taxonomy:
- **Departments**: Administration, Engineering, Quality, Manufacturing, etc.
- **Document Types**: KnowledgeBase, Process, WorkInstruction, Manual, Form
- **Organization Levels**: Sector, Division, Campus, Program
- **Standards & References**: ISO standards, document cross-references

### 2. **Metadata-Aware Clustering**
Clustering now:
- Uses vector similarity as base
- Boosts similarity for same department (40% closer)
- Boosts similarity for same document type (20% closer)
- Automatically merges clusters with identical metadata
- Provides detailed diagnostics

### 3. **Filename Intelligence**
Automatically extracts from patterns like:
- `WI-400-008-PC.docx` → WorkInstruction, ProcessControl
- `LC-M-0110M.pdf` → KnowledgeBase, Manufacturing
- `ASIC-E-2020b.docx` → Engineering, revision 'b'

## ⚠️ IMPORTANT: You MUST Re-Run From Scratch

The previous run used:
- ❌ Placeholder document content `"[PDF Content from file.pdf]"`
- ❌ All embeddings were nearly identical
- ❌ Clustering couldn't work with similar embeddings

Now we have:
- ✅ Real document content extraction
- ✅ Meaningful embeddings
- ✅ LLM entity extraction with taxonomy
- ✅ Smart clustering

## 🚀 Steps to Re-Run

### Step 1: Purge Old Data
```powershell
python purge_databases_quick.py
```

This wipes:
- PostgreSQL embeddings (created from placeholder content)
- Neo4j knowledge graph

### Step 2: Run Fresh Analysis
```powershell
python quickstart.py
```

This will:
1. Extract **real content** from all documents (PDF, DOCX, Excel, CSV)
2. Create **meaningful embeddings** from actual text
3. Use **LLM to classify** each document with proper entities
4. Create **meaningful clusters** based on content + metadata
5. Build knowledge graph with rich relationships

## Expected Improvements

### Before (Previous Run):
```
❌ Entities: Just "Sample Org" for 10,529 instances  
❌ Clusters: 1564 clusters (1 per document)
❌ Content: "[PDF Content from file.pdf]"
❌ Embeddings: All nearly identical
```

### After (New Run):
```
✅ Entities: Real departments (Engineering, Quality, etc.)
✅ Entities: Document types properly classified
✅ Entities: Standards, cross-references extracted
✅ Clusters: Meaningful groups by department + content similarity
✅ Content: Actual extracted text from documents
✅ Embeddings: Unique per document
✅ LLM Analysis: Claude reviews each document
```

## Performance Notes

### LLM API Calls
- **1565 documents × 1 LLM call each** = ~1565 API calls
- With Claude Sonnet: ~$1.50-$3.00 total (very affordable)
- Each call analyzes document and applies taxonomy
- Cached after first run

### Time Estimate
- Document extraction: ~5-10 minutes
- Embedding generation: ~10-15 minutes  
- LLM entity extraction: ~15-30 minutes
- Clustering & analysis: ~2-5 minutes
- **Total: 30-60 minutes for full corpus**

## Monitoring Progress

Watch for these log messages:

```
Phase 2: Generate Document Embeddings
  Embedded: ASIC-E-2020b.pdf (3 chunks)    ← Real content, multiple chunks!
  
Phase 4: Entity Extraction & Resolution
  LLM analyzing: ASIC-E-2020b.pdf          ← Claude reviewing document
  Extracted 5 entities                      ← Real entities!
  
Phase 7: Document Clustering
  Similarity matrix - Mean: 0.234          ← Documents are different!
  Applied 45623 metadata-based boosts      ← Smart clustering
  Merged 234 clusters with metadata        ← Intelligent merging
  Final: 87 clusters from 1565 documents   ← Meaningful grouping!
  Largest: 125, Average: 18.0, Singletons: 15
```

## Troubleshooting

### "ANTHROPIC_API_KEY not found"
Make sure your `.env` file has:
```bash
ANTHROPIC_API_KEY=your_actual_api_key_here
```

### "Still getting 1:1 clusters"
Check the console output for:
- Similarity matrix statistics (should show variance)
- Number of metadata boosts applied
- Cluster distribution before/after merging

If still 1:1, the issue might be:
- Embeddings weren't regenerated (purge database first!)
- Documents have very different content (expected for diverse corpus)

### "Too slow"
For faster testing:
1. Create a subset of documents in a test folder
2. Update `SOURCE_DIRECTORY` in `.env`
3. Run on smaller set first

## Validation

After the run, check:

### 1. Entity Quality
```powershell
# Look at entity_report.json
# Should see departments like "Engineering", "Quality", etc.
# Not just "Sample Org"
```

### 2. Cluster Quality
```powershell
# Look at cluster_report.json
# Should see clusters with 5-50+ documents
# Grouped by department/type
```

### 3. Embedding Quality
```powershell
# Query PostgreSQL directly
SELECT doc_id, chunk_id, LEFT(content, 100) as preview
FROM document_embeddings
LIMIT 5;

# Content should be real text, not "[PDF Content...]"
```

## Success Criteria

✅ Multiple chunks per document (not just 1)  
✅ Real entity names from taxonomy  
✅ Clusters with 10-100+ documents each  
✅ Meaningful cluster names (same dept/type)  
✅ Rich cross-references detected  
✅ Knowledge graph with real relationships  

Happy analyzing! 🚀

