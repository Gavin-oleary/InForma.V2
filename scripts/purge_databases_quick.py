"""
Quick Database Purge Utility (NO CONFIRMATION)
USE WITH CAUTION - Immediately purges both databases without prompting!
For rapid development iteration only.
"""

import asyncio
import os
from dotenv import load_dotenv
import asyncpg

load_dotenv()


async def purge_postgresql_silent():
    """Silently drop and recreate PostgreSQL tables"""
    host = os.getenv('PGVECTOR_HOST', 'localhost')
    port = int(os.getenv('PGVECTOR_PORT', 5432))
    database = os.getenv('PGVECTOR_DATABASE', 'document_analysis')
    user = os.getenv('PGVECTOR_USERNAME', 'postgres')
    password = os.getenv('PGVECTOR_PASSWORD', 'password')
    
    try:
        conn = await asyncpg.connect(
            host=host, port=port, database=database, user=user, password=password
        )
        
        await conn.execute("DROP TABLE IF EXISTS document_embeddings CASCADE;")
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
        await conn.execute("""
            CREATE TABLE document_embeddings (
                id SERIAL PRIMARY KEY,
                doc_id VARCHAR(50) NOT NULL,
                chunk_id VARCHAR(100) NOT NULL,
                content TEXT NOT NULL,
                embedding vector(384) NOT NULL,
                metadata JSONB,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(doc_id, chunk_id)
            );
        """)
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS document_embeddings_embedding_idx 
            ON document_embeddings 
            USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100);
        """)
        await conn.close()
        return True
    except Exception as e:
        print(f"PostgreSQL error: {e}")
        return False


def purge_neo4j_silent():
    """Silently delete all Neo4j nodes"""
    try:
        from neo4j import GraphDatabase
        
        uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
        username = os.getenv('NEO4J_USERNAME', 'neo4j')
        password = os.getenv('NEO4J_PASSWORD', 'password')
        database = os.getenv('NEO4J_DATABASE', 'neo4j')
        
        driver = GraphDatabase.driver(uri, auth=(username, password))
        with driver.session(database=database) as session:
            session.run("MATCH (n) DETACH DELETE n")
        driver.close()
        return True
    except Exception as e:
        print(f"Neo4j error: {e}")
        return False


async def main():
    print("🔥 QUICK PURGE - Wiping databases...")
    pg = await purge_postgresql_silent()
    neo = purge_neo4j_silent()
    
    if pg and neo:
        print("✅ Both databases purged")
    else:
        print(f"⚠️  PostgreSQL: {'✅' if pg else '❌'} | Neo4j: {'✅' if neo else '❌'}")


if __name__ == "__main__":
    asyncio.run(main())

