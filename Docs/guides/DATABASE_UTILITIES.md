# Database Utility Scripts

Utility scripts for managing PostgreSQL + pgvector and Neo4j databases during development.

## Scripts Overview

### 1. `purge_databases.py` - Safe Purge (RECOMMENDED)

**Purpose**: Safely purge both databases with confirmation prompt

**Usage**:
```powershell
python purge_databases.py
```

**Features**:
- ✅ Requires explicit "YES" confirmation
- ✅ Shows what will be deleted before proceeding
- ✅ Displays statistics (node count, relationship count)
- ✅ Recreates tables with proper schema
- ✅ Creates vector indexes
- ✅ Summary report after completion

**When to use**: 
- Before running a fresh analysis
- When you want to start from a clean state
- When testing is complete and you want to reset

---

### 2. `purge_databases_quick.py` - Instant Purge (CAUTION)

**Purpose**: Instantly purge both databases without confirmation

**Usage**:
```powershell
python purge_databases_quick.py
```

**Features**:
- ⚠️  NO confirmation required
- ⚠️  Immediately deletes all data
- ⚡ Fast - minimal output
- ✅ Returns success/failure status

**When to use**:
- Rapid development iteration
- Automated testing scripts
- When you're absolutely sure

**⚠️  WARNING**: This script is dangerous! It will immediately wipe both databases without asking. Only use when you're certain.

---

## What Gets Purged

### PostgreSQL + pgvector
- ❌ Drops `document_embeddings` table (all embeddings and chunks)
- ✅ Recreates empty table with proper schema
- ✅ Recreates vector similarity index
- ✅ Ensures pgvector extension is enabled

### Neo4j
- ❌ Deletes all nodes (Documents, Entities, Clusters, etc.)
- ❌ Deletes all relationships (REFERENCES, BELONGS_TO, etc.)
- ✅ Leaves database structure intact

## Configuration

Both scripts use environment variables from your `.env` file:

```bash
# PostgreSQL
PGVECTOR_HOST=localhost
PGVECTOR_PORT=5432
PGVECTOR_DATABASE=document_analysis
PGVECTOR_USERNAME=postgres
PGVECTOR_PASSWORD=your_password

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_password
NEO4J_DATABASE=neo4j
```

## Typical Workflow

### Development Iteration

```powershell
# 1. Purge databases (quick version for rapid iteration)
python purge_databases_quick.py

# 2. Run analysis
python quickstart.py

# 3. Check results, find issues, make code changes

# 4. Repeat from step 1
```

### Testing New Features

```powershell
# 1. Safe purge with confirmation
python purge_databases.py
# Type: YES

# 2. Run analysis with new feature
python quickstart.py

# 3. Verify results
```

### Before Production Run

```powershell
# 1. Safe purge to ensure clean state
python purge_databases.py
# Type: YES

# 2. Run full analysis on all documents
python run_analyzer.py
```

## Safety Features

### `purge_databases.py` Safety Features:
1. **Confirmation prompt** - Must type "YES" exactly
2. **Shows targets** - Displays what will be deleted
3. **Statistics** - Shows node/relationship counts
4. **Summary report** - Confirms what was deleted
5. **Error handling** - Graceful failures with messages

### Both Scripts:
- ✅ Use environment variables (no hardcoded credentials)
- ✅ Connection testing before operations
- ✅ Transaction safety where applicable
- ✅ Detailed error messages

## Troubleshooting

### "Connection failed" errors

**PostgreSQL**:
```powershell
# Test connection
psql -U postgres -h localhost -d document_analysis
```

**Neo4j**:
- Check Neo4j Desktop is running
- Verify http://localhost:7474 is accessible
- Confirm database name matches `.env`

### "Module not found" errors

```powershell
# Install missing dependencies
pip install asyncpg neo4j python-dotenv
```

### Permission errors

Ensure your database users have DROP/CREATE privileges:
- PostgreSQL: User needs CREATE, DROP permissions
- Neo4j: User needs write access to database

## Advanced Usage

### Purge Only PostgreSQL

Edit `purge_databases.py` and comment out the Neo4j section:
```python
# pg_success = await purge_postgresql()
# neo4j_success = purge_neo4j()  # Comment this out
```

### Purge Only Neo4j

Similar approach - comment out PostgreSQL section.

### Automated Testing

Use `purge_databases_quick.py` in test scripts:
```python
import subprocess

# Clean databases before test
subprocess.run(["python", "purge_databases_quick.py"])

# Run test
# ...
```

## Database Schema Reference

### PostgreSQL - `document_embeddings` Table

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Primary key |
| doc_id | VARCHAR(50) | Document identifier |
| chunk_id | VARCHAR(100) | Chunk identifier |
| content | TEXT | Chunk text content |
| embedding | vector(384) | Embedding vector (384 dimensions) |
| metadata | JSONB | Document metadata |
| created_at | TIMESTAMP | Creation timestamp |

**Indexes**:
- Primary key on `id`
- Unique constraint on `(doc_id, chunk_id)`
- IVFFlat index on `embedding` for cosine similarity search

### Neo4j - Node Types

- **Document**: Represents a document
- **Entity**: Extracted entities (organizations, systems, etc.)
- **Cluster**: Document clusters

### Neo4j - Relationship Types

- **REFERENCES**: Document references another
- **BELONGS_TO**: Document belongs to cluster
- **MENTIONS**: Document mentions entity
- **RELATED_TO**: General relationship

## Best Practices

1. **Always backup production data** before purging
2. **Use the safe version** (`purge_databases.py`) unless rapid iteration
3. **Test with small datasets** before full corpus
4. **Verify `.env` settings** before running
5. **Check database status** after purging

## See Also

- `ENV_SETUP.md` - Environment variable configuration
- `ENVIRONMENT_SETUP_SUMMARY.md` - Setup overview
- `quickstart.py` - Main analysis script
- `run_analyzer.py` - Alternative analysis entry point

