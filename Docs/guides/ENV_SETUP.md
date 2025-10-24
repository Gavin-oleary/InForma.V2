# Environment Variables Setup

This document explains how to configure the environment variables for the Distributed Document Analysis System.

## Quick Setup

1. Create a `.env` file in the project root (or run `quickstart.py` which will create one automatically)
2. Copy the template below and fill in your credentials
3. Save the file

## Environment Variables Template

```bash
# LLM API Keys
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

# PostgreSQL + pgvector Configuration
PGVECTOR_HOST=localhost
PGVECTOR_PORT=5432
PGVECTOR_DATABASE=document_analysis
PGVECTOR_USERNAME=postgres
PGVECTOR_PASSWORD=your_postgres_password_here

# Neo4j Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your_neo4j_password_here
NEO4J_DATABASE=neo4j

# Optional: Override default source directory
# SOURCE_DIRECTORY=C:\Users\Gavin\Desktop\sector_prop\docs

# Optional: LLM Provider Selection (claude or openai)
# LLM_PROVIDER=claude
```

## Variable Descriptions

### LLM Configuration

- **ANTHROPIC_API_KEY**: Your Anthropic/Claude API key (required if using Claude)
- **OPENAI_API_KEY**: Your OpenAI API key (required if using GPT models)
- **LLM_PROVIDER**: Which LLM provider to use (`claude` or `openai`, default: `claude`)

### PostgreSQL + pgvector

These settings configure the vector database for semantic search:

- **PGVECTOR_HOST**: PostgreSQL server hostname (default: `localhost`)
- **PGVECTOR_PORT**: PostgreSQL server port (default: `5432`)
- **PGVECTOR_DATABASE**: Database name (default: `document_analysis`)
- **PGVECTOR_USERNAME**: Database username (default: `postgres`)
- **PGVECTOR_PASSWORD**: Database password (required)

### Neo4j Configuration

These settings configure the knowledge graph database:

- **NEO4J_URI**: Neo4j connection URI (default: `bolt://localhost:7687`)
- **NEO4J_USERNAME**: Neo4j username (default: `neo4j`)
- **NEO4J_PASSWORD**: Neo4j password (required)
- **NEO4J_DATABASE**: Neo4j database name (default: `neo4j`)

### Optional Settings

- **SOURCE_DIRECTORY**: Override the default document source directory
- **LLM_PROVIDER**: Choose which LLM to use (`claude` or `openai`)

## Security Notes

- **Never commit the `.env` file to version control**
- The `.env` file should be listed in `.gitignore`
- Keep your API keys and passwords secure
- Use different credentials for development and production environments

## Verification

After creating your `.env` file, you can verify it's working by running:

```powershell
python quickstart.py
```

The script will check your configuration and report any issues.

## Troubleshooting

### "Module 'dotenv' not found"
Install the required package:
```powershell
pip install python-dotenv
```

### "Connection failed" errors
- Verify PostgreSQL is running: `psql -U postgres -h localhost`
- Verify Neo4j is running: Check Neo4j Desktop or `http://localhost:7474`
- Check that your credentials in `.env` match your database settings

### Environment variables not loading
- Ensure the `.env` file is in the project root directory
- Check that there are no spaces around the `=` signs in `.env`
- Restart your terminal/IDE after creating the `.env` file

