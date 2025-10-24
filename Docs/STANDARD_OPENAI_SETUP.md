# Standard OpenAI Embeddings Setup
**Date:** October 22, 2025  
**Purpose:** Configure doc_analysis to use Standard OpenAI API for embeddings

---

## 🎯 Quick Setup (3 Steps)

### Step 1: Set Your OpenAI API Key

```powershell
# PowerShell
$env:OPENAI_API_KEY = "sk-proj-your-key-here"

# Verify it's set
python -c "import os; print('API Key:', 'SET' if os.getenv('OPENAI_API_KEY') else 'NOT SET')"
```

### Step 2: Verify config.yaml

Your `config.yaml` should have:

```yaml
vector_db:
  enabled: true
  provider: "pgvector"
  host: localhost
  port: 5432
  database: document_analysis
  username: postgres
  password: admin
  
  # Standard OpenAI embeddings
  embedding_model: "text-embedding-3-small"  # Recommended
  dimension: 1536
```

### Step 3: Test It

```bash
python scripts/validate_pgpt_integration.py --test embedding
```

**Expected output:**
```
================================================================================
TEST 4: Embedding Generation
================================================================================
  Provider: openai
  Model: text-embedding-3-small
  Expected dimension: 1536
  Using: Standard OpenAI
✓ Generated embedding with dimension: 1536
✓ Dimension matches expected: 1536
✓ Generated 3 batch embeddings
```

---

## 📊 OpenAI Embedding Models

| Model | Dimension | Performance | Cost/1M Tokens | Use Case |
|-------|-----------|-------------|----------------|----------|
| **text-embedding-3-small** | 1536 | ⭐⭐⭐⭐ | $0.020 | **Recommended** - Best balance |
| text-embedding-3-large | 3072 | ⭐⭐⭐⭐⭐ | $0.130 | Highest quality |
| text-embedding-ada-002 | 1536 | ⭐⭐⭐ | $0.100 | Legacy (5× more expensive) |

**Recommendation:** Use `text-embedding-3-small` - it's:
- ✅ 5× cheaper than ada-002
- ✅ Better performance than ada-002
- ✅ Same dimension (1536)
- ✅ Perfect for RAG applications

---

## 💰 Cost Estimate

**For 1000 documents:**
- ~10,000 chunks
- ~125 tokens/chunk average
- ~1.25M tokens total
- **Cost: $0.025** (text-embedding-3-small)
- **Cost: $0.163** (text-embedding-3-large)

---

## 🚀 Running Phase 06

```bash
# Make sure API key is set
$env:OPENAI_API_KEY = "sk-proj-..."

# Run Phase 06
python src/pipeline/phase_06_vector_population.py --output-directory reports
```

**Expected output:**
```
Initializing vector database service...
  Database: document_analysis @ localhost:5432
  Embedding model: text-embedding-3-small (dim: 1536)
  Provider: openai
✓ Vector service initialized

Processing 150 documents...
  ✓ Successfully processed 150 documents
  ✓ Generated 3750 chunks
```

---

## 🔧 Configuration Options

### Option 1: text-embedding-3-small (Recommended)

```yaml
# config.yaml
vector_db:
  embedding_model: "text-embedding-3-small"
  dimension: 1536
```

**Best for:**
- ✅ Cost-effective production
- ✅ Good retrieval quality
- ✅ General RAG applications

### Option 2: text-embedding-3-large (High Quality)

```yaml
# config.yaml
vector_db:
  embedding_model: "text-embedding-3-large"
  dimension: 3072
```

**Best for:**
- ✅ Maximum retrieval quality
- ✅ Complex semantic search
- ✅ When cost is less important

### Option 3: text-embedding-ada-002 (Legacy)

```yaml
# config.yaml
vector_db:
  embedding_model: "text-embedding-ada-002"
  dimension: 1536
```

**Only use if:**
- You need compatibility with existing embeddings
- Otherwise, use text-embedding-3-small instead

---

## 🐛 Troubleshooting

### Error: "OPENAI_API_KEY environment variable not set"

**Solution:**
```powershell
$env:OPENAI_API_KEY = "sk-proj-your-key-here"
```

### Error: "Incorrect API key provided"

**Solutions:**
1. Verify your API key at https://platform.openai.com/api-keys
2. Make sure you're using the full key starting with `sk-proj-` or `sk-`
3. Check for extra spaces or quotes

### Error: "Rate limit exceeded"

**Solutions:**
1. Wait a minute and retry
2. Reduce batch size in config:
   ```yaml
   pipeline:
     vector_population:
       batch_size: 10  # Reduce from 50
   ```

### Wrong dimension error

If you switch models:

```bash
# Drop and recreate with new dimension
python src/pipeline/phase_06_vector_population.py --output-directory reports --force
```

---

## ✅ Verification Checklist

Before running Phase 06:

- [ ] `OPENAI_API_KEY` environment variable set
- [ ] `config.yaml` has `text-embedding-3-small` (or your choice)
- [ ] `dimension` matches model (1536 for 3-small, 3072 for 3-large)
- [ ] PostgreSQL running and accessible
- [ ] Database credentials correct in config

**Quick test:**
```bash
# Test API key
python -c "from openai import OpenAI; client = OpenAI(); print('API key valid!')"

# Test embeddings
python scripts/validate_pgpt_integration.py --test embedding

# If both pass, run Phase 06
python src/pipeline/phase_06_vector_population.py --output-directory reports
```

---

## 🎯 Summary

### Your Setup
- ✅ **Provider:** Standard OpenAI (not Azure)
- ✅ **Model:** text-embedding-3-small (recommended)
- ✅ **Dimension:** 1536
- ✅ **Cost:** ~$0.025 for 1000 docs

### Next Steps
1. Set `OPENAI_API_KEY` environment variable
2. Test with `python scripts/validate_pgpt_integration.py --test embedding`
3. Run Phase 06 to populate vector database
4. Query with private-gpt!

---

**You're all set for Standard OpenAI! 🚀**

