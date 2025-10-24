"""
Database Purge Utility
Cleans PostgreSQL + pgvector and Neo4j databases for fresh analysis runs
Use with caution - this deletes all data!
"""

import asyncio
import os
from dotenv import load_dotenv
import asyncpg

# Load environment variables
load_dotenv()


async def purge_postgresql():
    """Drop and recreate PostgreSQL + pgvector tables"""
    print("\n" + "="*80)
    print("PURGING POSTGRESQL + PGVECTOR DATABASE")
    print("="*80)
    
    # Get config from environment
    host = os.getenv('PGVECTOR_HOST', 'localhost')
    port = int(os.getenv('PGVECTOR_PORT', 5432))
    database = os.getenv('PGVECTOR_DATABASE', 'document_analysis')
    user = os.getenv('PGVECTOR_USERNAME', 'postgres')
    password = os.getenv('PGVECTOR_PASSWORD', 'password')
    
    print(f"Connecting to: {host}:{port}/{database}")
    
    try:
        # Connect to database
        conn = await asyncpg.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password
        )
        
        # Drop existing tables
        print("Dropping tables...")
        await conn.execute("DROP TABLE IF EXISTS document_embeddings CASCADE;")
        print("✓ Dropped document_embeddings table")
        
        # Recreate tables with pgvector
        print("Recreating tables...")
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
        print("✓ Created document_embeddings table")
        
        # Create index for faster similarity search
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS document_embeddings_embedding_idx 
            ON document_embeddings 
            USING ivfflat (embedding vector_cosine_ops)
            WITH (lists = 100);
        """)
        print("✓ Created vector similarity index")
        
        await conn.close()
        
        print("\n✅ PostgreSQL database purged and reset successfully")
        return True
        
    except Exception as e:
        print(f"\n❌ Error purging PostgreSQL: {e}")
        return False


def purge_neo4j():
    """Delete all nodes and relationships in Neo4j"""
    print("\n" + "="*80)
    print("PURGING NEO4J DATABASE")
    print("="*80)
    
    try:
        from neo4j import GraphDatabase
        
        # Get config from environment
        uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
        username = os.getenv('NEO4J_USERNAME', 'neo4j')
        password = os.getenv('NEO4J_PASSWORD', 'password')
        database = os.getenv('NEO4J_DATABASE', 'neo4j')
        
        print(f"Connecting to: {uri}")
        print(f"Database: {database}")
        
        # Connect to Neo4j
        driver = GraphDatabase.driver(uri, auth=(username, password))
        
        with driver.session(database=database) as session:
            # Get count before deletion
            result = session.run("MATCH (n) RETURN count(n) as count")
            node_count = result.single()['count']
            
            result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
            rel_count = result.single()['count']
            
            print(f"Found {node_count} nodes and {rel_count} relationships")
            
            if node_count > 0 or rel_count > 0:
                # Delete all nodes and relationships
                print("Deleting all nodes and relationships...")
                session.run("MATCH (n) DETACH DELETE n")
                print("✓ All nodes and relationships deleted")
            else:
                print("✓ Database already empty")
        
        driver.close()
        
        print("\n✅ Neo4j database purged successfully")
        return True
        
    except ImportError:
        print("\n⚠️  Neo4j driver not installed. Skipping Neo4j purge.")
        print("   Install with: pip install neo4j")
        return False
    except Exception as e:
        print(f"\n❌ Error purging Neo4j: {e}")
        print("   Make sure Neo4j is running and credentials are correct")
        return False


async def main():
    """Main purge function with safety confirmation"""
    
    print("\n" + "="*80)
    print("DATABASE PURGE UTILITY")
    print("="*80)
    print("\n⚠️  WARNING: This will DELETE ALL DATA from both databases!")
    print("\nDatabases to purge:")
    print(f"  1. PostgreSQL: {os.getenv('PGVECTOR_HOST', 'localhost')}:{os.getenv('PGVECTOR_PORT', 5432)}")
    print(f"     Database: {os.getenv('PGVECTOR_DATABASE', 'document_analysis')}")
    print(f"  2. Neo4j: {os.getenv('NEO4J_URI', 'bolt://localhost:7687')}")
    print(f"     Database: {os.getenv('NEO4J_DATABASE', 'neo4j')}")
    
    # Safety confirmation
    print("\n" + "-"*80)
    response = input("Are you sure you want to purge ALL data? (type 'YES' to confirm): ")
    
    if response != 'YES':
        print("\n❌ Purge cancelled. No data was deleted.")
        return
    
    print("\n🔥 Starting database purge...\n")
    
    # Purge both databases
    pg_success = await purge_postgresql()
    neo4j_success = purge_neo4j()
    
    # Summary
    print("\n" + "="*80)
    print("PURGE SUMMARY")
    print("="*80)
    print(f"PostgreSQL: {'✅ Success' if pg_success else '❌ Failed'}")
    print(f"Neo4j:      {'✅ Success' if neo4j_success else '❌ Failed'}")
    
    if pg_success and neo4j_success:
        print("\n✅ All databases purged successfully!")
        print("   You can now run a fresh analysis.")
    else:
        print("\n⚠️  Some databases failed to purge. Check errors above.")
    
    print("="*80 + "\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n❌ Purge cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")

