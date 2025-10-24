# ✅ Azure OpenAI Support Added!

## What's New

The pipeline now supports **three LLM providers**:

1. **Anthropic Claude** (Default - Best cost/performance)
2. **OpenAI** (Direct API)
3. **Azure OpenAI** (Enterprise - NEW!)

## Why Azure OpenAI?

Perfect for enterprise environments:
- ✅ **Data Privacy**: Your data stays in your Azure tenant
- ✅ **Compliance**: GDPR, HIPAA, SOC 2, etc.
- ✅ **Security**: Azure AD integration
- ✅ **Cost Control**: Better quota management
- ✅ **Regional**: Deploy in specific regions

## Quick Setup

### 1. Create Azure OpenAI Resource

**Azure Portal:**
1. Go to [portal.azure.com](https://portal.azure.com)
2. Create resource → Search "Azure OpenAI"
3. Create with your subscription
4. Deploy a model (GPT-4 or GPT-3.5-Turbo)

**Azure CLI:**
```bash
az cognitiveservices account create \
  --name my-doc-analysis-openai \
  --resource-group doc-analysis-rg \
  --kind OpenAI \
  --sku S0 \
  --location eastus
```

### 2. Get Credentials

From Azure Portal:
1. Your OpenAI resource → **Keys and Endpoint**
2. Copy **KEY 1**
3. Copy **Endpoint** URL
4. Note your **Deployment Name**

### 3. Configure Environment

Edit your `.env` file:

```bash
# Azure OpenAI
AZURE_OPENAI_API_KEY=your-key-here
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=your-deployment-name

# Set as primary provider
LLM_PROVIDER=azure
```

### 4. Test Connection

```bash
python test_llm_providers.py
```

This will test all three providers and show you which ones are working.

### 5. Run Pipeline

```bash
python scripts/run_pipeline.py --source C:\path\to\documents
```

The pipeline will now use Azure OpenAI!

## Configuration Files Updated

### `config.yaml`
```yaml
llm:
  primary_provider: "azure"  # Changed from "claude"
  
  model:
    claude: "claude-sonnet-4-5-20250929"
    openai: "gpt-4-turbo-preview"
    azure: "gpt-4"  # NEW
  
  api_keys:
    claude: ${ANTHROPIC_API_KEY}
    openai: ${OPENAI_API_KEY}
    azure: ${AZURE_OPENAI_API_KEY}  # NEW
  
  azure:  # NEW section
    endpoint: ${AZURE_OPENAI_ENDPOINT}
    deployment: ${AZURE_OPENAI_DEPLOYMENT}
    api_version: "2024-02-15-preview"
```

## New Files Created

1. **`src/services/llm_service.py`**
   - Unified LLM interface
   - Supports Claude, OpenAI, and Azure
   - Automatic cost tracking
   - Batch processing support

2. **`docs/guides/AZURE_OPENAI_SETUP.md`**
   - Complete Azure setup guide
   - Troubleshooting tips
   - Cost comparison
   - Security best practices

3. **`test_llm_providers.py`**
   - Test all three providers
   - Validates configuration
   - Shows cost per call
   - Recommends best provider

4. **`env.example.txt`**
   - Updated with Azure variables
   - Clear documentation
   - All three providers

## Using the LLM Service

### In Your Code

```python
from src.services.llm_service import LLMService, create_llm_service

# Method 1: Direct initialization
llm = LLMService(provider="azure")

# Method 2: From configuration
llm = create_llm_service(config)

# Generate text
response = await llm.generate(
    prompt="Analyze this document...",
    system_prompt="You are a document analyst.",
    max_tokens=4000,
    temperature=0.0
)

print(f"Response: {response.content}")
print(f"Cost: ${response.cost}")
print(f"Tokens: {response.tokens_used}")

# Batch processing
responses = await llm.batch_generate(
    prompts=["Prompt 1", "Prompt 2", "Prompt 3"]
)

# Get usage stats
stats = llm.get_usage_stats()
print(f"Total cost: ${stats['total_cost']}")
```

## Cost Comparison

For 1500 document corpus:

| Provider | Model | Estimated Cost |
|----------|-------|----------------|
| **Claude** | Sonnet 4.5 | **$8** ⭐ Cheapest |
| **Azure** | GPT-4 Turbo | $14 |
| **Azure** | GPT-3.5 Turbo | $0.70 |
| **OpenAI** | GPT-4 Turbo | $14 |
| **OpenAI** | GPT-4 | $42 |

**Recommendation:**
- **Testing**: Claude Sonnet or Azure GPT-3.5 Turbo
- **Production**: Claude Sonnet (best value) or Azure GPT-4 Turbo (if compliance required)

## Switching Providers

### Quick Switch

Just change one environment variable:

```bash
# Use Claude (default, cheapest)
LLM_PROVIDER=claude

# Use OpenAI
LLM_PROVIDER=openai

# Use Azure (enterprise)
LLM_PROVIDER=azure
```

### Per-Task Configuration

Advanced: Use different providers for different tasks:

```yaml
pipeline:
  schema_discovery:
    provider: "azure"  # Enterprise data stays in Azure
    
  llm_enrichment:
    provider: "claude"  # Cost-effective bulk processing
    
  conflict_detection:
    provider: "azure"  # Critical analysis in Azure
```

## Testing

### Test All Providers

```bash
python test_llm_providers.py
```

Output:
```
================================================================================
LLM PROVIDER TESTING
================================================================================

Testing CLAUDE
================================================================================
[1/3] Initializing claude client...
  [OK] Client initialized with model: claude-sonnet-4-5-20250929
[2/3] Testing generation...
  [OK] Generation successful
  Response: 2 + 2 equals 4.
  Tokens: 45
  Cost: $0.000135

[SUCCESS] CLAUDE is fully functional!

Testing OPENAI
... 

Testing AZURE
...

TEST SUMMARY
================================================================================
  [OK]   CLAUDE     ✓
  [OK]   OPENAI     ✓
  [OK]   AZURE      ✓

RECOMMENDATIONS
================================================================================
✓ You have 3 working provider(s): claude, openai, azure

[RECOMMENDED] Use Claude for best cost/performance
```

## Troubleshooting

### Azure Connection Issues

```bash
# Test your credentials
python -c "
from src.services.llm_service import LLMService
import asyncio

async def test():
    llm = LLMService(provider='azure')
    response = await llm.generate('Test')
    print(f'Success! Cost: ${response.cost}')

asyncio.run(test())
"
```

### Common Errors

**"Resource not found"**
- Check your deployment name
- List deployments: `az cognitiveservices account deployment list ...`

**"Invalid API key"**
- Regenerate key in Azure Portal
- Update `.env` file

**"Quota exceeded"**
- Check quota in Azure Portal
- Request quota increase

## Documentation

- **Full Guide**: `docs/guides/AZURE_OPENAI_SETUP.md`
- **Config Guide**: `CONFIG_GUIDE.md`
- **LLM Service Code**: `src/services/llm_service.py`
- **Test Script**: `test_llm_providers.py`

## Next Steps

1. ✅ Azure OpenAI support implemented
2. ✅ Configuration files updated
3. ✅ Documentation created
4. ✅ Test script provided

**Now:**
1. Copy `env.example.txt` to see all required variables
2. Set up your preferred provider (Claude, OpenAI, or Azure)
3. Run `python test_llm_providers.py` to validate
4. Run your pipeline!

---

**Questions?** See `docs/guides/AZURE_OPENAI_SETUP.md` for detailed setup instructions.

