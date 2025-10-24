# Azure OpenAI Embeddings Setup
**Date:** October 22, 2025  
**Purpose:** Configure doc_analysis to use Azure OpenAI for embeddings

---

## 🎯 Overview

The system now loads **all configuration from `config.yaml`** - no more hardcoded values! It supports:
- ✅ **Azure OpenAI** (uses deployment names)
- ✅ **Standard OpenAI** (uses model names)
- ✅ **Local SentenceTransformers** (offline)

---

## ⚙️ Configuration Steps

### Step 1: Update `config.yaml`

```yaml
# Vector Database - PostgreSQL + pgvector
vector_db:
  enabled: true
  provider: "pgvector"
  host: localhost
  port: 5432
  database: document_analysis
  username: postgres
  password: admin
  
  # For Azure OpenAI - use your DEPLOYMENT name (not model name!)
  embedding_model: "text-embedding-ada-002"  # Your Azure deployment name
  dimension: 1536
  
  table_name: "document_embeddings"
```

**Important:** For Azure OpenAI, `embedding_model` should be your **deployment name**, not the model name!

### Step 2: Set Environment Variables

The system auto-detects Azure vs Standard OpenAI based on environment variables:

```powershell
# For Azure OpenAI (PowerShell)
$env:AZURE_OPENAI_ENDPOINT = "https://your-resource.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "your-azure-api-key"
$env:AZURE_OPENAI_API_VERSION = "2024-02-15-preview"  # Optional, defaults to this

# Verify they're set
python -c "import os; print('Azure Endpoint:', os.getenv('AZURE_OPENAI_ENDPOINT')); print('Azure Key:', 'SET' if os.getenv('AZURE_OPENAI_API_KEY') else 'NOT SET')"
```

**For Standard OpenAI (if you're not using Azure):**
```powershell
$env:OPENAI_API_KEY = "sk-your-openai-key"
```

---

## 🔍 How Auto-Detection Works

The `PgVectorService.from_config()` method:

1. **Loads config.yaml** from project root
2. **Expands environment variables** (`${VAR_NAME}` format)
3. **Detects provider:**
   - If `AZURE_OPENAI_ENDPOINT` + `AZURE_OPENAI_API_KEY` are set → **Azure OpenAI**
   - Else if model name includes `ada-002` or `text-embedding` → **Standard OpenAI**
   - Else if model starts with `sentence-transformers/` → **Local model**
4. **Initializes appropriate client**

---

## 📋 Azure OpenAI Deployment Names

In Azure, you create **deployments** with custom names. Common setup:

| Azure Deployment Name | Underlying Model | Dimension |
|----------------------|------------------|-----------|
| `text-embedding-ada-002` | text-embedding-ada-002 | 1536 |
| `text-embedding-3-small` | text-embedding-3-small | 1536 |
| `text-embedding-3-large` | text-embedding-3-large | 3072 |

**Check your Azure deployment name:**
1. Go to Azure OpenAI Studio
2. Navigate to "Deployments"
3. Copy the **Deployment name** (not model name)
4. Put that in `config.yaml` as `embedding_model`

---

## 🚀 Usage

### Running Phase 06

```bash
# Set Azure environment variables (if not already in your .env)
$env:AZURE_OPENAI_ENDPOINT = "https://your-resource.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "your-key"

# Run Phase 06 (uses config.yaml automatically)
python src/pipeline/phase_06_vector_population.py --output-directory reports
```

**Expected Output:**
```
Initializing vector database service...
  Database: document_analysis @ localhost:5432
  Embedding model: text-embedding-ada-002 (dim: 1536)
  Provider: Azure OpenAI
```

### Testing Embeddings

```bash
# Test embedding generation
python scripts/validate_pgpt_integration.py --test embedding
```

**Expected Output:**
```
================================================================================
TEST 4: Embedding Generation
================================================================================
  Provider: openai
  Model: text-embedding-ada-002
  Expected dimension: 1536
  Using: Azure OpenAI
✓ Generated embedding with dimension: 1536
✓ Dimension matches expected: 1536
✓ Generated 3 batch embeddings
```

---

## 🔧 Configuration Options

### Option 1: Azure OpenAI (Recommended for you)

```yaml
# config.yaml
vector_db:
  embedding_model: "text-embedding-ada-002"  # Your Azure deployment name
  dimension: 1536
```

```powershell
# Environment
$env:AZURE_OPENAI_ENDPOINT = "https://your-resource.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "your-key"
```

### Option 2: Standard OpenAI

```yaml
# config.yaml
vector_db:
  embedding_model: "text-embedding-3-small"  # OpenAI model name
  dimension: 1536
```

```powershell
# Environment
$env:OPENAI_API_KEY = "sk-your-key"
```

### Option 3: Local SentenceTransformers

```yaml
# config.yaml
vector_db:
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
  dimension: 384
```

No environment variables needed (works offline).

---

## 🐛 Troubleshooting

### Error: "model `text-embeddings-ada-002` does not exist"

**Problem:** Using model name instead of deployment name, or wrong API key

**Solutions:**
1. Check your Azure deployment name in Azure Portal
2. Use deployment name (not model name) in config
3. Verify environment variables are set:
   ```powershell
   python -c "import os; print(os.getenv('AZURE_OPENAI_ENDPOINT')); print(os.getenv('AZURE_OPENAI_API_KEY'))"
   ```

### Error: "OPENAI_API_KEY environment variable not set"

**Problem:** No OpenAI keys set

**Solution:** Set Azure keys (for Azure OpenAI):
```powershell
$env:AZURE_OPENAI_ENDPOINT = "https://..."
$env:AZURE_OPENAI_API_KEY = "..."
```

### Error: "config.yaml not found"

**Problem:** Running from wrong directory

**Solution:** Run from project root:
```bash
cd C:\Users\Gavin\Desktop\sector_prop\doc_analysis
python src/pipeline/phase_06_vector_population.py --output-directory reports
```

### Wrong dimension error

**Problem:** Database has 384-dim vectors but config says 1536

**Solution:** Either:
- Drop and recreate tables (if empty)
- OR change config back to 384 and use local model
- OR use `--force` flag to regenerate all embeddings

```bash
# Recreate with new dimension
python src/pipeline/phase_06_vector_population.py --output-directory reports --force
```

---

## 📊 Benefits of Azure OpenAI

| Benefit | Description |
|---------|-------------|
| **Enterprise Security** | Data doesn't leave Azure |
| **SLA** | 99.9% uptime guarantee |
| **Private Network** | Can use VNet integration |
| **Compliance** | HIPAA, SOC 2, etc. |
| **Billing** | Integrated with Azure billing |
| **Rate Limits** | Higher than standard OpenAI |

---

## 💰 Cost Comparison

**Azure OpenAI text-embedding-ada-002:**
- $0.0001 per 1K tokens
- Same as standard OpenAI

**For 1000 documents:**
- ~10,000 chunks
- ~125 tokens/chunk average
- ~1.25M tokens total
- **Cost: ~$0.125** (one-time)

---

## ✅ Quick Verification Checklist

Before running Phase 06:

- [ ] `config.yaml` has your Azure deployment name in `embedding_model`
- [ ] `dimension` matches your deployment (1536 for ada-002)
- [ ] `AZURE_OPENAI_ENDPOINT` environment variable set
- [ ] `AZURE_OPENAI_API_KEY` environment variable set
- [ ] PostgreSQL database running and accessible
- [ ] Database credentials in config.yaml are correct

Run verification:

```bash
# Test config loading
python -c "from src.services.vector_service import PgVectorService; svc = PgVectorService.from_config(); print('Config loaded successfully'); print(f'Provider: {svc.embedding_provider}'); print(f'Model: {svc.embedding_model_name}')"

# Test embeddings
python scripts/validate_pgpt_integration.py --test embedding
```

---

## 🎯 Summary

### What Changed
- ✅ All hardcoded defaults removed from `PgVectorService.__init__()`
- ✅ Added `PgVectorService.from_config()` classmethod
- ✅ Loads all settings from `config.yaml`
- ✅ Auto-detects Azure vs Standard OpenAI
- ✅ Phase 06 and validation scripts use `.from_config()`

### What You Need to Do
1. ✅ Update `config.yaml` with your Azure deployment name
2. ✅ Set Azure environment variables
3. ✅ Run validation test
4. ✅ Run Phase 06

### Your Next Command

```powershell
# Set environment variables
$env:AZURE_OPENAI_ENDPOINT = "https://your-resource.openai.azure.com/"
$env:AZURE_OPENAI_API_KEY = "your-azure-key"

# Test embeddings
python scripts/validate_pgpt_integration.py --test embedding

# If successful, run Phase 06
python src/pipeline/phase_06_vector_population.py --output-directory reports
```

---

**All configuration now comes from `config.yaml` - no more hardcoded values! 🎉**

