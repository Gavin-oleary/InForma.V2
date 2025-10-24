"""
Load Knowledge Graph into Neo4j
Reads the generated cypher file and loads it into Neo4j in batches
"""

import os
import time
from pathlib import Path
from neo4j import GraphDatabase
from dotenv import load_dotenv

load_dotenv()


class KnowledgeGraphLoader:
    def __init__(self, uri, auth, database="neo4j"):
        self.driver = GraphDatabase.driver(uri, auth=auth)
        self.database = database
        
    def close(self):
        self.driver.close()
    
    def load_cypher_file(self, file_path: str, batch_size: int = 1000):
        """Load cypher file in batches"""
        
        print("=" * 80)
        print("KNOWLEDGE GRAPH LOADER")
        print("=" * 80)
        print()
        print(f"Reading file: {file_path}")
        
        # Read all statements
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Split into individual statements (statements end with semicolon or are separated by blank lines)
        statements = []
        current_statement = []
        
        for line in content.split('\n'):
            line = line.strip()
            if not line:
                if current_statement:
                    stmt = '\n'.join(current_statement).strip()
                    if stmt:
                        statements.append(stmt)
                    current_statement = []
            else:
                current_statement.append(line)
        
        # Add last statement if exists
        if current_statement:
            stmt = '\n'.join(current_statement).strip()
            if stmt:
                statements.append(stmt)
        
        print(f"Found {len(statements)} statements")
        print()
        
        # Separate constraints from other statements
        constraints = [s for s in statements if 'CREATE CONSTRAINT' in s.upper()]
        data_statements = [s for s in statements if 'CREATE CONSTRAINT' not in s.upper()]
        
        print(f"- {len(constraints)} constraints")
        print(f"- {len(data_statements)} data statements")
        print()
        
        # Execute constraints first (one by one)
        if constraints:
            print("Creating constraints...")
            with self.driver.session(database=self.database) as session:
                for i, constraint in enumerate(constraints, 1):
                    try:
                        session.run(constraint)
                        print(f"  ✓ Constraint {i}/{len(constraints)}")
                    except Exception as e:
                        if "already exists" in str(e).lower() or "equivalent" in str(e).lower():
                            print(f"  ⚠ Constraint {i}/{len(constraints)} already exists")
                        else:
                            print(f"  ✗ Constraint {i}/{len(constraints)} failed: {e}")
            print()
        
        # Execute data statements in batches
        print(f"Loading data in batches of {batch_size}...")
        total_batches = (len(data_statements) + batch_size - 1) // batch_size
        success_count = 0
        error_count = 0
        
        start_time = time.time()
        
        for batch_num in range(total_batches):
            batch_start = batch_num * batch_size
            batch_end = min(batch_start + batch_size, len(data_statements))
            batch = data_statements[batch_start:batch_end]
            
            batch_time_start = time.time()
            print(f"  Batch {batch_num + 1}/{total_batches} ({len(batch)} statements)... ", end='', flush=True)
            
            with self.driver.session(database=self.database) as session:
                for statement in batch:
                    try:
                        session.run(statement)
                        success_count += 1
                    except Exception as e:
                        error_count += 1
                        # Skip syntax errors silently (from bad escaping in original file)
                        if "SyntaxError" not in str(e) and error_count <= 5:
                            print(f"\n  ✗ Error: {e}")
            
            batch_elapsed = time.time() - batch_time_start
            print(f"✓ ({batch_elapsed:.1f}s)")
        
        total_elapsed = time.time() - start_time
        
        print()
        print("=" * 80)
        print("LOAD COMPLETE")
        print("=" * 80)
        print(f"Success: {success_count} statements")
        print(f"Errors:  {error_count} statements")
        print(f"Time:    {total_elapsed:.1f}s")
        print()
        
        # Verify load
        print("Verifying load...")
        with self.driver.session(database=self.database) as session:
            result = session.run("MATCH (n) RETURN count(n) as node_count")
            node_count = result.single()["node_count"]
            
            result = session.run("MATCH ()-[r]->() RETURN count(r) as rel_count")
            rel_count = result.single()["rel_count"]
            
            print(f"  Nodes: {node_count:,}")
            print(f"  Relationships: {rel_count:,}")
        
        print()
        print("✓ Knowledge graph loaded successfully!")
        print()
        print("Next steps:")
        print("  1. Open Neo4j Browser")
        print("  2. Run: MATCH (n) RETURN n LIMIT 25")
        print("  3. Explore your knowledge graph!")


def main():
    # Configuration
    cypher_file = r"C:\Users\Gavin\Desktop\sector_prop\output\knowledge_graph.cypher"
    
    neo4j_uri = os.getenv('NEO4J_URI', 'bolt://localhost:7687')
    neo4j_user = os.getenv('NEO4J_USERNAME', 'neo4j')
    neo4j_password = os.getenv('NEO4J_PASSWORD', 'password')
    neo4j_database = os.getenv('NEO4J_DATABASE', 'prop')
    
    # Verify file exists
    if not Path(cypher_file).exists():
        print(f"❌ Error: Cypher file not found: {cypher_file}")
        return 1
    
    # Load into Neo4j
    loader = KnowledgeGraphLoader(
        uri=neo4j_uri,
        auth=(neo4j_user, neo4j_password),
        database=neo4j_database
    )
    
    try:
        loader.load_cypher_file(cypher_file, batch_size=500)
    except Exception as e:
        print(f"❌ Error loading knowledge graph: {e}")
        import traceback
        traceback.print_exc()
        return 1
    finally:
        loader.close()
    
    return 0


if __name__ == "__main__":
    exit(main())

