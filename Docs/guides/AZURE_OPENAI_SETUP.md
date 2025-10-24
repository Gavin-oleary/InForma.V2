# Azure OpenAI Setup Guide

This guide explains how to configure the pipeline to use Azure OpenAI instead of direct Anthropic Claude or OpenAI APIs.

## Why Use Azure OpenAI?

Azure OpenAI is ideal for enterprise environments because it provides:

- **Data Privacy**: Your data stays in your Azure tenant
- **Compliance**: Meets enterprise compliance requirements (GDPR, HIPAA, etc.)
- **Security**: Integrated with Azure Active Directory
- **Cost Control**: Better billing and quota management
- **Regional Deployment**: Data residency in specific regions

## Prerequisites

1. **Azure Subscription**: Active Azure subscription
2. **Azure OpenAI Resource**: Created in Azure Portal
3. **Model Deployment**: At least one GPT-4 or GPT-3.5 deployment

## Step 1: Create Azure OpenAI Resource

### Via Azure Portal

1. Go to [Azure Portal](https://portal.azure.com)
2. Click **Create a resource**
3. Search for **Azure OpenAI**
4. Click **Create**
5. Fill in:
   - **Subscription**: Your subscription
   - **Resource Group**: Create new or use existing
   - **Region**: Choose region (e.g., East US, West Europe)
   - **Name**: Give it a unique name (e.g., `my-doc-analysis-openai`)
   - **Pricing tier**: Standard S0
6. Click **Review + Create**
7. Wait for deployment (1-2 minutes)

### Via Azure CLI

```bash
# Login to Azure
az login

# Create resource group
az group create \
  --name doc-analysis-rg \
  --location eastus

# Create Azure OpenAI resource
az cognitiveservices account create \
  --name my-doc-analysis-openai \
  --resource-group doc-analysis-rg \
  --kind OpenAI \
  --sku S0 \
  --location eastus
```

## Step 2: Deploy a Model

### Via Azure Portal

1. Go to your Azure OpenAI resource
2. Click **Model deployments** (or **Azure OpenAI Studio**)
3. Click **Create new deployment**
4. Select:
   - **Model**: gpt-4 (or gpt-35-turbo for lower cost)
   - **Deployment name**: `gpt-4-deployment` (remember this name!)
   - **Model version**: Latest
   - **Deployment type**: Standard
5. Click **Create**

### Via Azure CLI

```bash
# Deploy GPT-4
az cognitiveservices account deployment create \
  --name my-doc-analysis-openai \
  --resource-group doc-analysis-rg \
  --deployment-name gpt-4-deployment \
  --model-name gpt-4 \
  --model-version "0613" \
  --model-format OpenAI \
  --scale-settings-scale-type "Standard"
```

## Step 3: Get Credentials

### Get API Key

1. Go to your Azure OpenAI resource
2. Click **Keys and Endpoint** in the left menu
3. Copy **KEY 1** (or KEY 2)
4. Copy **Endpoint** URL

### Get Endpoint URL

The endpoint URL looks like:
```
https://your-resource-name.openai.azure.com/
```

## Step 4: Configure Pipeline

### Update `.env` File

Copy your `.env copy` file to `.env` (if you haven't already):

```bash
cp ".env copy" .env
```

Edit `.env` and add:

```bash
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your-actual-api-key-here
AZURE_OPENAI_ENDPOINT=https://your-resource-name.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4-deployment
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Set Azure as primary provider
LLM_PROVIDER=azure
```

### Update `config.yaml`

Update `config.yaml` or `config/local.yaml`:

```yaml
llm:
  primary_provider: "azure"
  
  model:
    azure: "gpt-4"  # Or "gpt-35-turbo"
  
  api_keys:
    azure: ${AZURE_OPENAI_API_KEY}
  
  azure:
    endpoint: ${AZURE_OPENAI_ENDPOINT}
    deployment: ${AZURE_OPENAI_DEPLOYMENT}
    api_version: "2024-02-15-preview"
```

## Step 5: Test Configuration

Create a test script `test_azure_openai.py`:

```python
import asyncio
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.services.llm_service import LLMService

async def test_azure():
    """Test Azure OpenAI connection"""
    
    print("Testing Azure OpenAI connection...")
    
    try:
        # Initialize Azure OpenAI client
        llm = LLMService(provider="azure")
        
        # Test simple prompt
        response = await llm.generate(
            prompt="What is 2+2? Answer in one sentence.",
            temperature=0.0
        )
        
        print(f"\n[SUCCESS] Azure OpenAI is working!")
        print(f"Model: {response.model}")
        print(f"Response: {response.content}")
        print(f"Tokens: {response.tokens_used}")
        print(f"Cost: ${response.cost:.4f}")
        
    except Exception as e:
        print(f"\n[ERROR] Azure OpenAI test failed:")
        print(f"  {e}")
        print("\nPlease check:")
        print("  1. AZURE_OPENAI_API_KEY is set correctly")
        print("  2. AZURE_OPENAI_ENDPOINT is correct")
        print("  3. AZURE_OPENAI_DEPLOYMENT exists")
        print("  4. Your Azure resource has quota available")
        return False
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_azure())
    sys.exit(0 if success else 1)
```

Run the test:

```bash
python test_azure_openai.py
```

## Step 6: Run Pipeline

Now run the pipeline with Azure OpenAI:

```bash
python scripts/run_pipeline.py \
  --source "C:\path\to\your\documents"
```

The pipeline will use Azure OpenAI for all LLM calls.

## Pricing Comparison

### Azure OpenAI Pricing (Per 1M tokens, as of 2024)

| Model | Input | Output |
|-------|--------|--------|
| GPT-4 Turbo | $10 | $30 |
| GPT-4 | $30 | $60 |
| GPT-3.5 Turbo | $0.50 | $1.50 |

### For 1500 Document Corpus

**With GPT-4 Turbo:**
- Estimated tokens: ~800K input, ~200K output
- Cost: (800K/1M × $10) + (200K/1M × $30) = $8 + $6 = **$14**

**With GPT-3.5 Turbo:**
- Same token usage
- Cost: (800K/1M × $0.50) + (200K/1M × $1.50) = $0.40 + $0.30 = **$0.70**

**Recommendation:**
- Use **GPT-3.5 Turbo** for testing (very cheap)
- Use **GPT-4 Turbo** for production (better quality)

## Advanced Configuration

### Using Multiple Deployments

You can have different deployments for different tasks:

```yaml
llm:
  primary_provider: "azure"
  
  azure:
    endpoint: ${AZURE_OPENAI_ENDPOINT}
    
    # Different deployments for different tasks
    deployments:
      schema_discovery: "gpt-4-deployment"
      enrichment: "gpt-35-turbo-deployment"  # Cheaper for bulk
      conflicts: "gpt-4-deployment"
```

### Regional Deployment

For data residency requirements:

```yaml
llm:
  azure:
    endpoint: "https://my-openai-westeurope.openai.azure.com/"  # EU region
    deployment: "gpt-4-eu-deployment"
```

### Private Endpoints

For maximum security, use Azure Private Link:

1. Create Virtual Network
2. Create Private Endpoint for Azure OpenAI
3. Update endpoint URL to private endpoint
4. Ensure pipeline runs in same VNet or has VPN access

## Troubleshooting

### Error: "Resource not found"

**Cause**: Deployment name is wrong

**Solution**:
```bash
# List your deployments
az cognitiveservices account deployment list \
  --name my-doc-analysis-openai \
  --resource-group doc-analysis-rg
```

Update `AZURE_OPENAI_DEPLOYMENT` with the correct name.

### Error: "Invalid API key"

**Cause**: Wrong API key

**Solution**:
1. Go to Azure Portal
2. Navigate to your OpenAI resource
3. Click **Keys and Endpoint**
4. Regenerate and copy KEY 1
5. Update `.env` file

### Error: "Rate limit exceeded"

**Cause**: Too many requests too fast

**Solution**:
```yaml
# In config.yaml
processing:
  batch_size: 5  # Reduce batch size
  max_workers: 2  # Reduce parallelism
```

### Error: "Quota exceeded"

**Cause**: Monthly quota limit reached

**Solution**:
1. Check quota in Azure Portal
2. Request quota increase:
   - Go to resource
   - Click **Quotas**
   - Request increase

## Security Best Practices

### 1. Use Managed Identity (Recommended)

Instead of API keys, use Azure Managed Identity:

```python
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
# LLM service can use this credential
```

### 2. Rotate API Keys

```bash
# Regenerate KEY 1 (while using KEY 2)
az cognitiveservices account keys regenerate \
  --name my-doc-analysis-openai \
  --resource-group doc-analysis-rg \
  --key-name key1
```

### 3. Use Key Vault

Store API keys in Azure Key Vault:

```python
from azure.keyvault.secrets import SecretClient
from azure.identity import DefaultAzureCredential

client = SecretClient(vault_url="https://myvault.vault.azure.net/", 
                     credential=DefaultAzureCredential())
api_key = client.get_secret("azure-openai-key").value
```

### 4. Enable Logging

Track all API calls:

```yaml
# config.yaml
logging:
  level: "INFO"
  file: "pipeline.log"
  
performance:
  track_llm_usage: true
  track_costs: true
```

## Cost Management

### Set Budget Alerts

1. Azure Portal → Cost Management + Billing
2. Create budget for your OpenAI resource
3. Set alerts at 50%, 80%, 100%

### Monitor Usage

```bash
# View cost in last 30 days
az consumption usage list \
  --start-date $(date -d '30 days ago' +%Y-%m-%d) \
  --end-date $(date +%Y-%m-%d)
```

### Limit Costs in Pipeline

```yaml
pipeline:
  llm_enrichment:
    max_batches: 50  # Limit to first 500 documents (50 × 10)
  
  conflict_detection:
    enable_llm_based: false  # Skip expensive LLM conflict detection
```

## Comparison with Other Providers

| Feature | Azure OpenAI | Claude (Anthropic) | OpenAI Direct |
|---------|-------------|-------------------|---------------|
| **Data Privacy** | ✅ Excellent | ❌ Shared | ❌ Shared |
| **Enterprise Support** | ✅ Yes | ⚠️ Limited | ⚠️ Limited |
| **Cost** | ⚠️ Same as OpenAI | ✅ Cheaper | ⚠️ Standard |
| **Performance** | ✅ GPT-4 | ✅ Claude Sonnet | ✅ GPT-4 |
| **Compliance** | ✅ Many certs | ⚠️ Limited | ⚠️ Limited |
| **Setup Complexity** | ⚠️ More complex | ✅ Simple | ✅ Simple |

## Next Steps

1. ✅ Set up Azure OpenAI resource
2. ✅ Configure `.env` file
3. ✅ Test connection
4. Run small test: `python scripts/run_pipeline.py --source ./test_docs`
5. Monitor costs in Azure Portal
6. Scale up to full corpus

---

For more information:
- [Azure OpenAI Documentation](https://learn.microsoft.com/en-us/azure/ai-services/openai/)
- [Azure OpenAI Pricing](https://azure.microsoft.com/en-us/pricing/details/cognitive-services/openai-service/)
- [Configuration Guide](../../CONFIG_GUIDE.md)

