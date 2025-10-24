# Configuration Guide

## Overview

The pipeline uses YAML configuration files to control all aspects of document analysis. Configuration files are located in the `config/` directory.

## Configuration Files

### `config/default.yaml`
The main configuration file with all settings for the NGSDS Sector Prop corpus.

### `config/example.yaml`
A template configuration file for new projects. Copy this and customize for your needs.

### `config/local.yaml` (create this)
Your local overrides. This file is gitignored and won't be committed.

## Quick Start

### 1. Set Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```bash
# LLM API Keys
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...

# Database Credentials
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password

PGVECTOR_HOST=localhost
PGVECTOR_PORT=5432
PGVECTOR_DATABASE=document_analysis
PGVECTOR_USERNAME=postgres
PGVECTOR_PASSWORD=your_password
```

### 2. Customize Configuration

Create `config/local.yaml`:

```yaml
# Override only what you need
source:
  directory: "/path/to/your/documents"

pipeline:
  llm_enrichment:
    max_batches: 10  # Limit for testing

  conflict_detection:
    enable_llm_based: false  # Save costs during testing
```

### 3. Use Configuration

The pipeline automatically loads configuration in this order:
1. `config/default.yaml` (base configuration)
2. `config/local.yaml` (your overrides, if present)
3. Command-line arguments (highest priority)

## Key Configuration Sections

### Source Configuration

Controls document discovery and ingestion:

```yaml
source:
  directory: "/path/to/documents"
  supported_formats: [pdf, docx, xlsx, csv, txt, md]
  recursive: true
  exclude_patterns:
    - "*.tmp"
    - "~$*"
```

**Key Settings:**
- `directory`: Path to your document corpus (REQUIRED)
- `recursive`: Search subdirectories
- `exclude_patterns`: Files/folders to skip

### LLM Configuration

Controls LLM provider and API settings:

```yaml
llm:
  primary_provider: "claude"  # claude, openai, or both
  model:
    claude: "claude-sonnet-4-5-20250929"
    openai: "gpt-4-turbo-preview"
  max_retries: 3
  timeout: 60
```

**Cost Optimization:**
- Use `claude` for better reasoning at lower cost
- Increase `timeout` for large batches
- Set `max_retries` based on your reliability needs

### Processing Configuration

Controls parallelization and chunking:

```yaml
processing:
  batch_size: 10        # Documents per batch
  max_workers: 5        # Parallel workers
  chunk_size: 2000      # Characters per chunk
  chunk_overlap: 200    # Overlap between chunks
```

**Performance Tuning:**
- Increase `batch_size` for faster processing (but higher cost)
- Reduce `max_workers` if you're rate-limited
- Adjust `chunk_size` based on your document types

### Pipeline Configuration

Controls each pipeline phase:

```yaml
pipeline:
  # Schema Discovery (Phase 01)
  schema_discovery:
    sample_size: 50  # Documents to analyze
    min_entity_frequency: 3
  
  # LLM Enrichment (Phase 04) - MOST IMPORTANT FOR COST
  llm_enrichment:
    batch_size: 10  # Documents per LLM call
    max_batches: null  # Limit for testing (null = unlimited)
    skip_if_baseline_sufficient: true
  
  # Conflict Detection (Phase 07)
  conflict_detection:
    enable_rule_based: true    # Fast, free
    enable_pattern_based: true # Fast, free
    enable_llm_based: true     # Slow, costs money
    llm_batch_size: 5
    max_pairs_to_analyze: 500
  
  # Checkpointing
  checkpointing:
    enabled: true
    directory: "checkpoints"
    save_after_each_phase: true
```

**Cost Control:**

For **testing** (low cost):
```yaml
pipeline:
  schema_discovery:
    sample_size: 20  # Smaller sample
  llm_enrichment:
    max_batches: 10  # Limit batches
  conflict_detection:
    enable_llm_based: false  # Skip expensive LLM conflicts
```

For **production** (full analysis):
```yaml
pipeline:
  schema_discovery:
    sample_size: 100  # Larger sample
  llm_enrichment:
    max_batches: null  # No limit
  conflict_detection:
    enable_llm_based: true  # Enable all detection
```

### Database Configuration

#### Neo4j (Knowledge Graph)

```yaml
neo4j:
  uri: ${NEO4J_URI}
  username: ${NEO4J_USERNAME}
  password: ${NEO4J_PASSWORD}
  database: ${NEO4J_DATABASE}
  batch_size: 1000
```

#### PostgreSQL + pgvector (Semantic Search)

```yaml
vector_db:
  enabled: true
  host: ${PGVECTOR_HOST}
  port: ${PGVECTOR_PORT}
  database: ${PGVECTOR_DATABASE}
  username: ${PGVECTOR_USERNAME}
  password: ${PGVECTOR_PASSWORD}
  embedding_model: "sentence-transformers/all-MiniLM-L6-v2"
```

### Performance Tracking

```yaml
performance:
  enable_metrics: true
  track_llm_usage: true
  track_costs: true
  metrics_file: "performance_metrics.json"
```

## Environment Variable Substitution

Configuration values can reference environment variables using `${VAR_NAME}`:

```yaml
neo4j:
  password: ${NEO4J_PASSWORD}
```

This allows you to:
1. Keep secrets out of config files
2. Share config files safely (no passwords in git)
3. Use different values per environment

## Command-Line Overrides

You can override config values from the command line:

```bash
# Override source directory
python scripts/run_pipeline.py --source /path/to/docs

# Override specific phase
python scripts/run_pipeline.py --phase phase_01_schema_discovery

# Force rerun
python scripts/run_pipeline.py --force-all
```

## Configuration Loading Order

1. **Base**: `config/default.yaml`
2. **Local**: `config/local.yaml` (if exists)
3. **CLI**: Command-line arguments
4. **Env**: Environment variables (for ${} references)

Later sources override earlier ones.

## Best Practices

### 1. Never Commit Secrets
```bash
# .gitignore already includes:
config/local.yaml
.env
```

### 2. Use Local Overrides
```yaml
# config/local.yaml
pipeline:
  llm_enrichment:
    max_batches: 5  # Testing limit
```

### 3. Test with Small Samples
```yaml
source:
  directory: "/path/to/test_corpus"  # Small test set

pipeline:
  schema_discovery:
    sample_size: 10
  llm_enrichment:
    max_batches: 3
```

### 4. Monitor Costs
```yaml
performance:
  track_costs: true
  metrics_file: "cost_tracking.json"
```

### 5. Use Checkpoints
```yaml
pipeline:
  checkpointing:
    enabled: true  # ALWAYS enable this!
```

## Troubleshooting

### "Configuration file not found"
- Make sure you're in the project root
- Check that `config/default.yaml` exists
- Use absolute paths if needed

### "Environment variable not set"
- Check your `.env` file
- Make sure variables are exported
- Restart your shell after editing `.env`

### "Database connection failed"
- Verify database is running
- Check credentials in `.env`
- Test connection manually first

## Example Configurations

### Small Test Run (< $1)
```yaml
source:
  directory: "/path/to/small_test"

pipeline:
  schema_discovery:
    sample_size: 10
  llm_enrichment:
    max_batches: 3
  conflict_detection:
    enable_llm_based: false
```

### Medium Production Run (~ $5-10)
```yaml
source:
  directory: "/path/to/medium_corpus"

pipeline:
  schema_discovery:
    sample_size: 50
  llm_enrichment:
    max_batches: 50
  conflict_detection:
    enable_llm_based: true
    max_pairs_to_analyze: 200
```

### Full Corpus Analysis (~ $10-20)
```yaml
source:
  directory: "C:\\Users\\Gavin\\Desktop\\sector_prop\\sector_prop_artifacts\\docs"

pipeline:
  schema_discovery:
    sample_size: 100
  llm_enrichment:
    max_batches: null  # Unlimited
  conflict_detection:
    enable_llm_based: true
    max_pairs_to_analyze: 500
```

---

For more details, see:
- [Pipeline Documentation](PIPELINE_README.md)
- [Quick Start Guide](QUICKSTART.md)
- [Environment Setup](docs/guides/ENV_SETUP.md)

