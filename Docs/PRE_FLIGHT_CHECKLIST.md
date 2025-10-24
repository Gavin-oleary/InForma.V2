# Pre-Flight Checklist ✈️

Complete this checklist before running the pipeline on real data.

## ☑️ 1. Environment Setup

### Python Environment
- [ ] Virtual environment activated: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Linux/Mac)
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] Python version 3.11+: `python --version`

### Environment Variables
- [ ] `.env` file created (copy from `env.example.txt`)
- [ ] LLM API key configured (choose one):
  - [ ] `ANTHROPIC_API_KEY` (recommended - cheapest)
  - [ ] `OPENAI_API_KEY`
  - [ ] `AZURE_OPENAI_API_KEY` + endpoint + deployment
- [ ] `LLM_PROVIDER` set to your chosen provider

### Test Environment
```bash
# Run this to verify Python setup
python -c "import anthropic, openai, neo4j, psycopg2; print('✓ All core packages installed')"
```

## ☑️ 2. Database Setup

### Neo4j (Knowledge Graph)
- [ ] Neo4j installed and running
- [ ] Accessible at `bolt://localhost:7687`
- [ ] Username/password set in `.env`
- [ ] Database created (default: `neo4j`)

**Quick Test:**
```bash
# Test Neo4j connection
python -c "from neo4j import GraphDatabase; driver = GraphDatabase.driver('bolt://localhost:7687', auth=('neo4j', 'your_password')); driver.verify_connectivity(); print('✓ Neo4j connected')"
```

### PostgreSQL + pgvector (Semantic Search)
- [ ] PostgreSQL installed and running
- [ ] pgvector extension installed
- [ ] Accessible at `localhost:5432`
- [ ] Database created: `document_analysis`
- [ ] Credentials set in `.env`

**Quick Test:**
```bash
# Test PostgreSQL connection
python -c "import psycopg2; conn = psycopg2.connect('host=localhost dbname=document_analysis user=postgres password=your_password'); print('✓ PostgreSQL connected')"
```

## ☑️ 3. Test Documents Ready

### Small Test Corpus (Start Here!)
- [ ] Create test directory: `test_corpus/`
- [ ] Add 5-10 sample documents
- [ ] Mix of formats: `.txt`, `.pdf`, `.docx`
- [ ] Total size: < 1 MB

**Recommended structure:**
```
test_corpus/
├── requirements_doc.txt
├── architecture_doc.pdf
├── api_specification.docx
├── user_guide.md
└── meeting_notes.txt
```

### Full Corpus (Later)
- [ ] Located at: `C:\Users\Gavin\Desktop\sector_prop\sector_prop_artifacts\docs`
- [ ] Document count: 1500+
- [ ] Ready for production run

## ☑️ 4. Configuration

### Config Files
- [ ] `config/default.yaml` - check source directory path
- [ ] Batch sizes appropriate for testing:
  - [ ] `llm_enrichment.max_batches: 5` (limit for first test)
  - [ ] `schema_discovery.sample_size: 10` (small sample)

### Cost Control
- [ ] `max_batches` set to limit LLM costs during testing
- [ ] Conflict detection LLM disabled for first run: `enable_llm_based: false`

## ☑️ 5. Validation

### Run Validators
```bash
# Validate configuration
python scripts/validate_config.py

# Validate code structure  
python scripts/verify_structure.py

# Run unit tests
python run_tests.py --suite unit
```

All should pass ✓

## ☑️ 6. First Test Run (5-10 Documents)

### Estimated Cost: $0.10 - $0.50
### Estimated Time: 2-5 minutes

```bash
# Create small test corpus
mkdir test_corpus
# Add 5-10 documents manually

# Run pipeline on test corpus
python scripts/run_pipeline.py --source test_corpus
```

**Expected Output:**
- ✓ Documents discovered: 5-10
- ✓ Schema discovered: ~3-5 entity types
- ✓ Entities extracted: 20-50
- ✓ Conflicts detected: 0-5
- ✓ Cost: < $0.50

## ☑️ 7. Second Test Run (50-100 Documents)

### Estimated Cost: $0.50 - $2.00
### Estimated Time: 5-10 minutes

```bash
# Create medium test corpus
mkdir test_corpus_medium
# Add 50-100 documents

# Run pipeline
python scripts/run_pipeline.py --source test_corpus_medium
```

## ☑️ 8. Production Run (1500+ Documents)

### Estimated Cost: $8-15
### Estimated Time: 10-20 minutes

```bash
# Run on full corpus
python scripts/run_pipeline.py \
  --source "C:\Users\Gavin\Desktop\sector_prop\sector_prop_artifacts\docs"
```

---

## 🚨 Troubleshooting

### Database Not Running
```bash
# Check Neo4j
# Windows: services.msc -> look for Neo4j
# Linux/Mac: sudo systemctl status neo4j

# Check PostgreSQL
# Windows: services.msc -> look for PostgreSQL
# Linux/Mac: sudo systemctl status postgresql
```

### LLM API Errors
```bash
# Test API key
python -c "from anthropic import Anthropic; client = Anthropic(); print('✓ API key valid')"
```

### Import Errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --force-reinstall
```

### Out of Memory
- Reduce `batch_size` in config
- Reduce `max_workers` in config
- Process fewer documents at a time

---

## 📊 Success Criteria

After first test run, you should have:

- [ ] `analysis_output/` directory created
- [ ] `analysis_output/discovered_schema.json` - Your taxonomy
- [ ] `analysis_output/reports/EXECUTIVE_SUMMARY.md` - Main report
- [ ] `analysis_output/knowledge_graph.cypher` - Neo4j import script
- [ ] `analysis_output/checkpoints/` - Resume points
- [ ] Cost < $1 for test run

---

## 🎯 Next Steps After Successful Test

1. Review the EXECUTIVE_SUMMARY.md
2. Check discovered schema quality
3. Verify entities make sense
4. Adjust configuration based on results
5. Scale up to full corpus
6. Query the knowledge graph in Neo4j

---

**Ready to proceed?** Start with Step 1 above!

