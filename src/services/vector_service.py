"""
PostgreSQL + pgvector Vector Database Service
Handles document embeddings, semantic search, and vector operations
Supports both OpenAI API and local SentenceTransformer models
"""

import asyncio
import json
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import asyncpg
from pgvector.asyncpg import register_vector
import logging
import os
import yaml
from pathlib import Path
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class VectorSearchResult:
    """Result from vector similarity search"""
    doc_id: str
    chunk_id: str
    content: str
    similarity: float
    metadata: Dict


class PgVectorService:
    """
    PostgreSQL + pgvector vector database service
    Handles embeddings storage and semantic search
    Supports OpenAI API, Azure OpenAI, and local SentenceTransformer models
    """
    
    @classmethod
    def from_config(cls, config_path: str = None):
        """
        Create PgVectorService from config file
        
        Args:
            config_path: Path to config.yaml (defaults to project root)
        
        Returns:
            Configured PgVectorService instance
        """
        if config_path is None:
            # Try to find config.yaml in project root
            current = Path(__file__).parent
            while current.parent != current:
                config_file = current / 'config.yaml'
                if config_file.exists():
                    config_path = str(config_file)
                    break
                current = current.parent
            
            if config_path is None:
                raise FileNotFoundError("config.yaml not found. Please specify config_path.")
        
        # Load config
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        vdb_config = config.get('vector_db', {})
        
        # Expand environment variables
        def expand_env(value):
            if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
                env_var = value[2:-1]
                return os.getenv(env_var, value)
            return value
        
        return cls(
            host=expand_env(vdb_config.get('host', 'localhost')),
            port=vdb_config.get('port', 5432),
            database=expand_env(vdb_config.get('database', 'document_analysis')),
            user=expand_env(vdb_config.get('username', 'postgres')),
            password=expand_env(vdb_config.get('password', '')),
            embedding_model=vdb_config.get('embedding_model', 'sentence-transformers/all-MiniLM-L6-v2'),
            dimension=vdb_config.get('dimension', 384),
            embedding_provider=vdb_config.get('embedding_provider', None)
        )
    
    def __init__(self, 
                 host: str,
                 port: int,
                 database: str,
                 user: str,
                 password: str,
                 embedding_model: str,
                 dimension: int,
                 embedding_provider: str = None):
        
        self.host = host
        self.port = port
        self.database = database
        self.user = user
        self.password = password
        self.dimension = dimension
        self.embedding_model_name = embedding_model
        
        # Connection pool
        self.pool: Optional[asyncpg.Pool] = None
        
        # Determine embedding provider
        if embedding_provider:
            self.embedding_provider = embedding_provider
        elif embedding_model in ['text-embeddings-ada-002', 'text-embedding-ada-002', 
                                 'text-embedding-3-small', 'text-embedding-3-large']:
            self.embedding_provider = 'openai'
        elif embedding_model.startswith('sentence-transformers/'):
            self.embedding_provider = 'sentence_transformers'
        else:
            # Default to sentence transformers for backward compatibility
            self.embedding_provider = 'sentence_transformers'
        
        # Initialize embedding model based on provider
        self.embedding_model = None
        self.openai_client = None
        self.is_azure = False  # Set to False for standard OpenAI
        
        if self.embedding_provider == 'openai':
            logger.info(f"Using Standard OpenAI embeddings: {embedding_model}")
            try:
                from openai import AsyncOpenAI
                api_key = os.getenv('OPENAI_API_KEY')
                if not api_key:
                    raise ValueError("OPENAI_API_KEY environment variable not set")
                self.openai_client = AsyncOpenAI(api_key=api_key)
                logger.info("Standard OpenAI client initialized")
            except ImportError:
                raise ImportError("openai package not installed. Run: pip install openai")
        else:
            logger.info(f"Loading local embedding model: {embedding_model}")
            try:
                from sentence_transformers import SentenceTransformer
        self.embedding_model = SentenceTransformer(embedding_model)
                logger.info("Local embedding model loaded")
            except ImportError:
                raise ImportError("sentence-transformers package not installed. Run: pip install sentence-transformers")
    
    async def initialize(self):
        """Initialize database connection and create tables"""
        
        logger.info("Initializing PostgreSQL + pgvector connection...")
        
        # Create connection pool with pgvector support
        self.pool = await asyncpg.create_pool(
            host=self.host,
            port=self.port,
            database=self.database,
            user=self.user,
            password=self.password,
            min_size=5,
            max_size=20,
            init=register_vector  # Register vector type for each connection
        )
        
        logger.info("Connection pool created with pgvector support")
        
        # Create extension and tables
        await self.create_schema()
        
        logger.info("pgvector service initialized successfully")
    
    async def create_schema(self):
        """Create pgvector extension and required tables"""
        
        async with self.pool.acquire() as conn:
            # Enable pgvector extension
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            
            # Create document_embeddings table
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS document_embeddings (
                    id SERIAL PRIMARY KEY,
                    doc_id VARCHAR(50) NOT NULL,
                    chunk_id VARCHAR(100) NOT NULL,
                    content TEXT NOT NULL,
                    embedding vector({self.dimension}) NOT NULL,
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(doc_id, chunk_id)
                );
            """)
            
            # Create index for vector similarity search using HNSW
            # HNSW (Hierarchical Navigable Small World) is faster than IVFFlat for most use cases
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS document_embeddings_embedding_idx 
                ON document_embeddings 
                USING hnsw (embedding vector_cosine_ops)
                WITH (m = 16, ef_construction = 64);
            """)
            
            # Create index on doc_id for fast lookups
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS document_embeddings_doc_id_idx 
                ON document_embeddings(doc_id);
            """)
            
            logger.info("Database schema created successfully")
    
    async def generate_embedding(self, text: str) -> np.ndarray:
        """
        Generate embedding vector for text
        Supports both OpenAI API and local SentenceTransformer models
        """
        
        if self.embedding_provider == 'openai':
            # Use OpenAI API
            try:
                response = await self.openai_client.embeddings.create(
                    model=self.embedding_model_name,
                    input=text
                )
                embedding = np.array(response.data[0].embedding)
                return embedding
            except Exception as e:
                logger.error(f"OpenAI embedding generation failed: {e}")
                raise
        else:
            # Use local SentenceTransformer model
        loop = asyncio.get_event_loop()
        embedding = await loop.run_in_executor(
            None,
            self.embedding_model.encode,
            text
        )
        return embedding
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[np.ndarray]:
        """
        Generate embeddings for multiple texts in batch
        Supports both OpenAI API and local SentenceTransformer models
        """
        
        if self.embedding_provider == 'openai':
            # Use OpenAI API (batch request)
            try:
                response = await self.openai_client.embeddings.create(
                    model=self.embedding_model_name,
                    input=texts
                )
                embeddings = [np.array(item.embedding) for item in response.data]
                return embeddings
            except Exception as e:
                logger.error(f"OpenAI batch embedding generation failed: {e}")
                raise
        else:
            # Use local SentenceTransformer model
        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            None,
            self.embedding_model.encode,
            texts
        )
        return embeddings
    
    async def insert_document_embeddings(self,
                                        doc_id: str,
                                        chunks: List[Dict[str, str]],
                                        metadata: Optional[Dict] = None):
        """
        Insert document chunk embeddings into database
        
        Args:
            doc_id: Document identifier
            chunks: List of dicts with 'chunk_id' and 'content'
            metadata: Optional metadata to store with embeddings
        """
        
        logger.info(f"Generating embeddings for {len(chunks)} chunks from {doc_id}")
        
        # Generate embeddings for all chunks
        texts = [chunk['content'] for chunk in chunks]
        embeddings = await self.generate_embeddings_batch(texts)
        
        # Prepare batch insert
        records = []
        for chunk, embedding in zip(chunks, embeddings):
            # Convert metadata dict to JSON string for JSONB column
            metadata_json = json.dumps(metadata) if metadata else None
            
            records.append((
                doc_id,
                chunk['chunk_id'],
                chunk['content'],
                embedding.tolist(),  # pgvector will handle list conversion
                metadata_json
            ))
        
        # Batch insert
        async with self.pool.acquire() as conn:
            await conn.executemany("""
                INSERT INTO document_embeddings 
                (doc_id, chunk_id, content, embedding, metadata)
                VALUES ($1, $2, $3, $4::vector, $5)
                ON CONFLICT (doc_id, chunk_id) 
                DO UPDATE SET 
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding,
                    metadata = EXCLUDED.metadata
            """, records)
        
        logger.info(f"Inserted {len(records)} embeddings for {doc_id}")
    
    async def search_similar(self,
                            query: str,
                            top_k: int = 10,
                            doc_id_filter: Optional[str] = None,
                            similarity_threshold: float = 0.0) -> List[VectorSearchResult]:
        """
        Search for similar document chunks using vector similarity
        
        Args:
            query: Search query text
            top_k: Number of results to return
            doc_id_filter: Optional filter to search within specific document
            similarity_threshold: Minimum similarity score (0-1)
        
        Returns:
            List of VectorSearchResult objects
        """
        
        # Generate query embedding
        query_embedding = await self.generate_embedding(query)
        
        # Build SQL query
        sql = """
            SELECT 
                doc_id,
                chunk_id,
                content,
                1 - (embedding <=> $1::vector) as similarity,
                metadata
            FROM document_embeddings
        """
        
        params = [query_embedding.tolist()]
        
        # Add document filter if specified
        if doc_id_filter:
            sql += " WHERE doc_id = $2"
            params.append(doc_id_filter)
        
        # Add similarity threshold
        if similarity_threshold > 0:
            where_clause = " WHERE" if not doc_id_filter else " AND"
            sql += f"{where_clause} (1 - (embedding <=> $1::vector)) >= ${len(params) + 1}"
            params.append(similarity_threshold)
        
        # Order by similarity and limit
        sql += f" ORDER BY embedding <=> $1::vector LIMIT {top_k}"
        
        # Execute query
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(sql, *params)
        
        # Convert to results
        results = []
        for row in rows:
            results.append(VectorSearchResult(
                doc_id=row['doc_id'],
                chunk_id=row['chunk_id'],
                content=row['content'],
                similarity=float(row['similarity']),
                metadata=row['metadata'] or {}
            ))
        
        logger.info(f"Found {len(results)} similar chunks for query: {query[:50]}...")
        
        return results
    
    async def search_by_document(self, doc_id: str) -> List[Dict]:
        """Retrieve all embeddings for a specific document"""
        
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT doc_id, chunk_id, content, metadata
                FROM document_embeddings
                WHERE doc_id = $1
                ORDER BY chunk_id
            """, doc_id)
        
        return [dict(row) for row in rows]
    
    async def find_similar_documents(self,
                                    doc_id: str,
                                    top_k: int = 5) -> List[Dict]:
        """
        Find documents most similar to a given document
        Uses average embedding of all chunks
        """
        
        # Get all embeddings for the source document
        async with self.pool.acquire() as conn:
            source_embeddings = await conn.fetch("""
                SELECT embedding
                FROM document_embeddings
                WHERE doc_id = $1
            """, doc_id)
        
        if not source_embeddings:
            logger.warning(f"No embeddings found for document {doc_id}")
            return []
        
        # Calculate average embedding (centroid)
        embeddings_array = np.array([
            np.array(row['embedding']) for row in source_embeddings
        ])
        avg_embedding = np.mean(embeddings_array, axis=0)
        
        # Find similar documents
        async with self.pool.acquire() as conn:
            similar_docs = await conn.fetch("""
                SELECT 
                    doc_id,
                    AVG(1 - (embedding <=> $1::vector)) as avg_similarity,
                    COUNT(*) as chunk_count
                FROM document_embeddings
                WHERE doc_id != $2
                GROUP BY doc_id
                ORDER BY avg_similarity DESC
                LIMIT $3
            """, avg_embedding.tolist(), doc_id, top_k)
        
        results = []
        for row in similar_docs:
            results.append({
                'doc_id': row['doc_id'],
                'similarity': float(row['avg_similarity']),
                'chunk_count': row['chunk_count']
            })
        
        return results
    
    async def delete_document_embeddings(self, doc_id: str):
        """Delete all embeddings for a document"""
        
        async with self.pool.acquire() as conn:
            result = await conn.execute("""
                DELETE FROM document_embeddings
                WHERE doc_id = $1
            """, doc_id)
        
        logger.info(f"Deleted embeddings for {doc_id}: {result}")
    
    async def get_statistics(self) -> Dict:
        """Get database statistics for all PGPT tables"""
        
        async with self.pool.acquire() as conn:
            # Get counts for each table
            embeddings_count = await conn.fetchval("""
                SELECT COUNT(*) FROM private_gpt.data_embeddings
            """)
            
            docstore_count = await conn.fetchval("""
                SELECT COUNT(*) FROM private_gpt.data_docstore
            """)
            
            indexstore_count = await conn.fetchval("""
                SELECT COUNT(*) FROM private_gpt.data_indexstore
            """)
            
            enrichment_count = await conn.fetchval("""
                SELECT COUNT(*) FROM private_gpt.pipeline_enrichment
            """)
            
            # Get table sizes
            embeddings_size = await conn.fetchval("""
                SELECT pg_size_pretty(pg_total_relation_size('private_gpt.data_embeddings'))
            """)
            
            docstore_size = await conn.fetchval("""
                SELECT pg_size_pretty(pg_total_relation_size('private_gpt.data_docstore'))
            """)
            
            indexstore_size = await conn.fetchval("""
                SELECT pg_size_pretty(pg_total_relation_size('private_gpt.data_indexstore'))
            """)
            
            enrichment_size = await conn.fetchval("""
                SELECT pg_size_pretty(pg_total_relation_size('private_gpt.pipeline_enrichment'))
            """)
        
        return {
            'data_embeddings': {
                'count': embeddings_count,
                'size': embeddings_size
            },
            'data_docstore': {
                'count': docstore_count,
                'size': docstore_size
            },
            'data_indexstore': {
                'count': indexstore_count,
                'size': indexstore_size
            },
            'pipeline_enrichment': {
                'count': enrichment_count,
                'size': enrichment_size
            }
        }
    
    async def create_pgpt_schema(self):
        """
        Create PGPT-compatible tables for private-gpt integration
        Creates data_docstore, data_embeddings, data_indexstore tables in private_gpt schema
        """
        
        async with self.pool.acquire() as conn:
            # Enable pgvector extension
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            
            # Create private_gpt schema
            await conn.execute("CREATE SCHEMA IF NOT EXISTS private_gpt;")
            
            # Create data_docstore table (LlamaIndex Document store)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS private_gpt.data_docstore (
                    id VARCHAR PRIMARY KEY,
                    doc_hash VARCHAR,
                    ref_doc_id VARCHAR,
                    metadata_ TEXT,
                    data_ TEXT
                );
            """)
            
            # Create data_embeddings table (LlamaIndex Vector store)
            await conn.execute(f"""
                CREATE TABLE IF NOT EXISTS private_gpt.data_embeddings (
                    id VARCHAR PRIMARY KEY,
                    embedding VECTOR({self.dimension}),
                    metadata_ TEXT,
                    node_id VARCHAR,
                    ref_doc_id VARCHAR,
                    _node_content TEXT,
                    _node_type VARCHAR,
                    document_id VARCHAR
                );
            """)
            
            # Create data_indexstore table (LlamaIndex Index store)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS private_gpt.data_indexstore (
                    id VARCHAR PRIMARY KEY,
                    index_struct TEXT
                );
            """)
            
            # Create indexes for fast lookups
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS data_embeddings_document_id_idx 
                ON private_gpt.data_embeddings(document_id);
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS data_embeddings_ref_doc_id_idx 
                ON private_gpt.data_embeddings(ref_doc_id);
            """)
            
            # Create HNSW index for vector similarity search
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS data_embeddings_embedding_idx 
                ON private_gpt.data_embeddings 
                USING hnsw (embedding vector_cosine_ops)
                WITH (m = 16, ef_construction = 64);
            """)
            
            logger.info("PGPT-compatible schema created successfully in private_gpt schema")
    
    async def create_pipeline_enrichment_table(self):
        """
        Create pipeline_enrichment table for detailed enrichment data in private_gpt schema
        This table stores comprehensive metadata from the analysis pipeline
        """
        
        async with self.pool.acquire() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS private_gpt.pipeline_enrichment (
                    id SERIAL PRIMARY KEY,
                    doc_id VARCHAR(100) NOT NULL UNIQUE,
                    filename VARCHAR(500),
                    file_path TEXT,
                    file_type VARCHAR(50),
                    department VARCHAR(200),
                    process_category VARCHAR(200),
                    item_type VARCHAR(200),
                    location_campus VARCHAR(200),
                    document_type VARCHAR(200),
                    status VARCHAR(100),
                    priority VARCHAR(50),
                    revision VARCHAR(50),
                    entities JSONB,
                    doc_references JSONB,
                    relationships JSONB,
                    overall_confidence FLOAT,
                    extraction_methods JSONB,
                    section_count INTEGER,
                    entity_count INTEGER,
                    content_length INTEGER,
                    pipeline_version VARCHAR(20) DEFAULT '1.0',
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    enriched_at TIMESTAMP,
                    search_vector tsvector
                );
            """)
            
            # Create indexes for fast lookups
            indexes = [
                ("idx_pipeline_doc_id", "doc_id"),
                ("idx_pipeline_department", "department"),
                ("idx_pipeline_process_category", "process_category"),
                ("idx_pipeline_item_type", "item_type"),
                ("idx_pipeline_location", "location_campus"),
            ]
            
            for idx_name, column in indexes:
                await conn.execute(f"""
                    CREATE INDEX IF NOT EXISTS {idx_name} 
                    ON private_gpt.pipeline_enrichment({column});
                """)
            
            # GIN index for JSONB columns
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_pipeline_entities 
                ON private_gpt.pipeline_enrichment USING gin(entities);
            """)
            
            await conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_pipeline_extraction_methods 
                ON private_gpt.pipeline_enrichment USING gin(extraction_methods);
            """)
            
            logger.info("pipeline_enrichment table created successfully in private_gpt schema")
    
    async def insert_docstore(self, 
                             doc_id: str,
                             doc_hash: str,
                             ref_doc_id: str,
                             metadata: Dict,
                             data: str):
        """
        Insert document into PGPT data_docstore table
        
        Args:
            doc_id: Document identifier
            doc_hash: Hash of document content
            ref_doc_id: Reference document ID
            metadata: Document metadata
            data: Serialized document data
        """
        
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO private_gpt.data_docstore 
                (id, doc_hash, ref_doc_id, metadata_, data_)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (id) 
                DO UPDATE SET 
                    doc_hash = EXCLUDED.doc_hash,
                    metadata_ = EXCLUDED.metadata_,
                    data_ = EXCLUDED.data_
            """, 
            doc_id,
            doc_hash,
            ref_doc_id,
            json.dumps(metadata),
            data
            )
    
    async def insert_indexstore(self, 
                               index_id: str,
                               index_struct: str):
        """
        Insert index structure into PGPT data_indexstore table
        
        Args:
            index_id: Index identifier
            index_struct: Serialized index structure
        """
        
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO private_gpt.data_indexstore 
                (id, index_struct)
                VALUES ($1, $2)
                ON CONFLICT (id) 
                DO UPDATE SET 
                    index_struct = EXCLUDED.index_struct
            """, 
            index_id,
            index_struct
            )
    
    async def insert_pgpt_embedding(self, 
                                   embedding_id: str,
                                   document_id: str,
                                   embedding: np.ndarray,
                                   metadata: Dict,
                                   node_content: str,
                                   node_type: str = "TextNode"):
        """
        Insert embedding into PGPT-compatible data_embeddings table
        
        Args:
            embedding_id: Unique ID for this embedding (e.g., chunk ID)
            document_id: Document identifier
            embedding: Embedding vector
            metadata: Metadata dict (will be converted to JSON string)
            node_content: Serialized TextNode content
            node_type: Node type (default: "TextNode")
        """
        
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO private_gpt.data_embeddings 
                (id, embedding, metadata_, node_id, ref_doc_id, 
                 _node_content, _node_type, document_id)
                VALUES ($1, $2::vector, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (id) 
                DO UPDATE SET 
                    embedding = EXCLUDED.embedding,
                    metadata_ = EXCLUDED.metadata_,
                    _node_content = EXCLUDED._node_content
            """, 
            embedding_id,
            embedding.tolist(),
            json.dumps(metadata),
            embedding_id,  # node_id same as id
            document_id,  # ref_doc_id
            node_content,
            node_type,
            document_id
            )
    
    async def insert_pgpt_embeddings_batch(self, records: List[Dict]):
        """
        Batch insert embeddings into PGPT data_embeddings table
        
        Args:
            records: List of dicts with keys:
                - embedding_id: str
                - document_id: str
                - embedding: np.ndarray or list
                - metadata: dict
                - node_content: str
                - node_type: str (optional)
        """
        
        prepared_records = []
        for record in records:
            embedding = record['embedding']
            if isinstance(embedding, np.ndarray):
                embedding = embedding.tolist()
            
            prepared_records.append((
                record['embedding_id'],
                embedding,
                json.dumps(record['metadata']),
                record['embedding_id'],  # node_id
                record['document_id'],  # ref_doc_id
                record['node_content'],
                record.get('node_type', 'TextNode'),
                record['document_id']
            ))
        
        async with self.pool.acquire() as conn:
            await conn.executemany("""
                INSERT INTO private_gpt.data_embeddings 
                (id, embedding, metadata_, node_id, ref_doc_id, 
                 _node_content, _node_type, document_id)
                VALUES ($1, $2::vector, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (id) 
                DO UPDATE SET 
                    embedding = EXCLUDED.embedding,
                    metadata_ = EXCLUDED.metadata_,
                    _node_content = EXCLUDED._node_content
            """, prepared_records)
        
        logger.info(f"Inserted {len(prepared_records)} embeddings into data_embeddings")
    
    async def insert_pipeline_enrichment(self, enrichment_data: Dict):
        """
        Insert enrichment data into pipeline_enrichment table
        
        Args:
            enrichment_data: Dict with enrichment fields
        """
        
        async with self.pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO private_gpt.pipeline_enrichment 
                (doc_id, filename, file_path, file_type, department, 
                 process_category, item_type, location_campus, document_type,
                 status, priority, revision, entities, doc_references, relationships,
                 overall_confidence, extraction_methods, section_count, 
                 entity_count, content_length, enriched_at)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 
                        $11, $12, $13, $14, $15, $16, $17, $18, $19, $20, $21)
                ON CONFLICT (doc_id) 
                DO UPDATE SET 
                    filename = EXCLUDED.filename,
                    department = EXCLUDED.department,
                    process_category = EXCLUDED.process_category,
                    item_type = EXCLUDED.item_type,
                    location_campus = EXCLUDED.location_campus,
                    entities = EXCLUDED.entities,
                    overall_confidence = EXCLUDED.overall_confidence,
                    enriched_at = EXCLUDED.enriched_at
            """,
            enrichment_data.get('doc_id'),
            enrichment_data.get('filename'),
            enrichment_data.get('file_path'),
            enrichment_data.get('file_type'),
            enrichment_data.get('department'),
            enrichment_data.get('process_category'),
            enrichment_data.get('item_type'),
            enrichment_data.get('location_campus'),
            enrichment_data.get('document_type'),
            enrichment_data.get('status'),
            enrichment_data.get('priority'),
            enrichment_data.get('revision'),
            enrichment_data.get('entities'),  # Already JSON string
            enrichment_data.get('references'),
            enrichment_data.get('relationships'),
            enrichment_data.get('overall_confidence'),
            enrichment_data.get('extraction_methods'),
            enrichment_data.get('section_count'),
            enrichment_data.get('entity_count'),
            enrichment_data.get('content_length'),
            datetime.now()
            )
        
        logger.info(f"Inserted enrichment data for {enrichment_data.get('doc_id')}")
    
    async def search_pgpt_embeddings(self,
                                    query: str,
                                    top_k: int = 10,
                                    metadata_filter: Optional[Dict] = None) -> List[Dict]:
        """
        Search PGPT data_embeddings table with metadata filtering
        
        Args:
            query: Search query text
            top_k: Number of results
            metadata_filter: Dict of metadata filters (e.g., {'department': 'Engineering'})
        
        Returns:
            List of search results with metadata
        """
        
        # Generate query embedding
        query_embedding = await self.generate_embedding(query)
        
        # Build SQL query
        sql = """
            SELECT 
                id,
                document_id,
                1 - (embedding <=> $1::vector) as similarity,
                metadata_,
                _node_content
            FROM private_gpt.data_embeddings
        """
        
        params = [query_embedding.tolist()]
        
        # Add metadata filters
        if metadata_filter:
            where_clauses = []
            for key, value in metadata_filter.items():
                params.append(f'$.{key}')
                params.append(value)
                where_clauses.append(f"metadata_::jsonb @> $${len(params)-1}::jsonb")
            
            if where_clauses:
                sql += " WHERE " + " AND ".join(where_clauses)
        
        sql += f" ORDER BY embedding <=> $1::vector LIMIT {top_k}"
        
        # Execute query
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(sql, *params)
        
        results = []
        for row in rows:
            metadata = json.loads(row['metadata_']) if row['metadata_'] else {}
            results.append({
                'id': row['id'],
                'document_id': row['document_id'],
                'similarity': float(row['similarity']),
                'metadata': metadata,
                'node_content': row['_node_content']
            })
        
        return results
    
    async def close(self):
        """Close database connection pool"""
        if self.pool:
            await self.pool.close()
            logger.info("Connection pool closed")


class HybridSearchService:
    """
    Hybrid search combining PostgreSQL vector search with Neo4j graph search
    """
    
    def __init__(self, 
                 pgvector_service: PgVectorService,
                 neo4j_connector=None):
        
        self.vector_db = pgvector_service
        self.graph_db = neo4j_connector
    
    async def hybrid_search(self,
                           query: str,
                           top_k: int = 10,
                           weights: Dict[str, float] = None) -> List[Dict]:
        """
        Perform hybrid search combining vector similarity and graph relationships
        
        Args:
            query: Search query
            top_k: Number of results
            weights: Dict with 'vector' and 'graph' weights (default: equal)
        
        Returns:
            Ranked list of search results
        """
        
        if weights is None:
            weights = {'vector': 0.7, 'graph': 0.3}
        
        # 1. Vector similarity search
        vector_results = await self.vector_db.search_similar(
            query=query,
            top_k=top_k * 2  # Get more candidates for re-ranking
        )
        
        # 2. Graph-based search (if Neo4j is available)
        graph_results = []
        if self.graph_db:
            graph_results = await self.graph_search(query, top_k * 2)
        
        # 3. Combine and re-rank results
        combined = self.combine_search_results(
            vector_results,
            graph_results,
            weights,
            top_k
        )
        
        return combined
    
    async def graph_search(self, query: str, top_k: int) -> List[Dict]:
        """
        Perform graph-based search using Neo4j
        Placeholder - implement based on your Neo4j schema
        """
        # TODO: Implement Neo4j graph search
        return []
    
    def combine_search_results(self,
                               vector_results: List[VectorSearchResult],
                               graph_results: List[Dict],
                               weights: Dict[str, float],
                               top_k: int) -> List[Dict]:
        """
        Combine and re-rank results from multiple search methods
        """
        
        # Create combined results with weighted scores
        doc_scores = {}
        
        # Add vector search results
        for i, result in enumerate(vector_results):
            doc_key = f"{result.doc_id}:{result.chunk_id}"
            rank_score = 1.0 / (i + 1)  # Reciprocal rank
            
            doc_scores[doc_key] = {
                'doc_id': result.doc_id,
                'chunk_id': result.chunk_id,
                'content': result.content,
                'vector_score': result.similarity,
                'rank_score': rank_score,
                'combined_score': result.similarity * weights['vector'],
                'metadata': result.metadata
            }
        
        # Add graph search results (placeholder)
        # TODO: Implement graph result scoring
        
        # Sort by combined score
        ranked = sorted(
            doc_scores.values(),
            key=lambda x: x['combined_score'],
            reverse=True
        )
        
        return ranked[:top_k]


# ============================================================================
# INTEGRATION WITH MAIN ANALYZER
# ============================================================================

class DocumentChunker:
    """Split documents into chunks for embedding"""
    
    @staticmethod
    def chunk_document(content: str,
                      chunk_size: int = 1000,
                      overlap: int = 200) -> List[Dict[str, str]]:
        """
        Split document into overlapping chunks
        
        Args:
            content: Document content
            chunk_size: Size of each chunk in characters
            overlap: Overlap between chunks
        
        Returns:
            List of dicts with chunk_id and content
        """
        
        chunks = []
        start = 0
        chunk_num = 0
        
        while start < len(content):
            end = start + chunk_size
            chunk_content = content[start:end]
            
            if chunk_content.strip():
                chunks.append({
                    'chunk_id': f'chunk-{chunk_num:04d}',
                    'content': chunk_content.strip()
                })
                chunk_num += 1
            
            start += chunk_size - overlap
        
        return chunks


async def example_usage():
    """Example of how to use the PgVectorService"""
    
    # Initialize service
    vector_service = PgVectorService(
        host="localhost",
        port=5432,
        database="document_analysis",
        user="postgres",
        password="password"
    )
    
    await vector_service.initialize()
    
    # Example: Add document embeddings
    sample_doc = """
    This is a sample document about knowledge graphs.
    It contains information about Neo4j and vector databases.
    We use embeddings to find semantically similar content.
    """
    
    # Chunk the document
    chunks = DocumentChunker.chunk_document(sample_doc, chunk_size=100, overlap=20)
    
    # Insert embeddings
    await vector_service.insert_document_embeddings(
        doc_id="DOC-001",
        chunks=chunks,
        metadata={'filename': 'sample.txt', 'type': 'text'}
    )
    
    # Search for similar content
    results = await vector_service.search_similar(
        query="information about graph databases",
        top_k=5
    )
    
    print("\nSearch Results:")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. Similarity: {result.similarity:.3f}")
        print(f"   Document: {result.doc_id}")
        print(f"   Content: {result.content[:100]}...")
    
    # Get statistics
    stats = await vector_service.get_statistics()
    print(f"\nDatabase Stats: {stats}")
    
    # Cleanup
    await vector_service.close()


if __name__ == "__main__":
    asyncio.run(example_usage())