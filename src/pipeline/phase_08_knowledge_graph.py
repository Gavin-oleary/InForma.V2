"""
Phase 08: Knowledge Graph Construction
- Build Neo4j knowledge graph from documents, entities, relationships
- Create document nodes with metadata
- Create entity nodes with properties
- Create relationship edges
- Add cluster information
- Generate Cypher import script

Output can be loaded into Neo4j for visualization and querying.
"""

import asyncio
import logging
from pathlib import Path
import sys
import json

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.core.document_processor import DistributedDocumentAnalyzer, DocumentRelationship
from src.utils.metrics_tracker import AnalysisMetrics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def build_knowledge_graph(analyzer, output_dir: Path):
    """Build Neo4j knowledge graph from analysis results"""
    
    cypher_statements = []
    
    print("\nBuilding knowledge graph...")
    
    # 1. Create constraints
    print("  Creating constraints...")
    cypher_statements.append("""
        CREATE CONSTRAINT document_id IF NOT EXISTS
        FOR (d:Document) REQUIRE d.id IS UNIQUE
    """)
    
    cypher_statements.append("""
        CREATE CONSTRAINT entity_id IF NOT EXISTS
        FOR (e:Entity) REQUIRE e.id IS UNIQUE
    """)
    
    # 2. Create document nodes
    print(f"  Creating {len(analyzer.documents)} document nodes...")
    for doc_id, doc in analyzer.documents.items():
        # Escape strings for Cypher
        content_preview = json.dumps(doc.content[:200])[1:-1]
        filename = json.dumps(doc.filename)[1:-1]
        path = json.dumps(doc.path)[1:-1]
        
        department = json.dumps(doc.department or 'Unknown')[1:-1]
        doc_type = json.dumps(doc.doc_type or 'Unknown')[1:-1]
        
        cypher = f"""
        CREATE (d:Document {{
            id: '{doc_id}',
            filename: '{filename}',
            path: '{path}',
            type: '{doc_type}',
            department: '{department}',
            content_preview: '{content_preview}',
            entity_count: {len(doc.entities)},
            section_count: {len(doc.sections)}
        }})
        """
        cypher_statements.append(cypher)
    
    # 3. Create entity nodes
    print("  Creating entity nodes...")
    entity_id = 0
    entity_map = {}
    
    # Build entity index
    for doc_id, doc in analyzer.documents.items():
        for entity in doc.entities:
            entity_text = entity.get('text', '')
            entity_type = entity.get('type', 'unknown')
            
            entity_key = (entity_type, entity_text.lower())
            
            if entity_key not in entity_map:
                entity_id += 1
                eid = f"ENT-{entity_id:05d}"
                entity_map[entity_key] = {
                    'id': eid,
                    'text': entity_text,
                    'type': entity_type,
                    'documents': set(),
                    'avg_confidence': []
                }
            
            entity_map[entity_key]['documents'].add(doc_id)
            entity_map[entity_key]['avg_confidence'].append(
                entity.get('confidence', 0.8)
            )
    
    # Create entity nodes
    for entity_key, entity_data in entity_map.items():
        entity_text_escaped = json.dumps(entity_data['text'])[1:-1]
        entity_type = entity_data['type']
        avg_conf = sum(entity_data['avg_confidence']) / len(entity_data['avg_confidence'])
        
        cypher = f"""
        CREATE (e:Entity:{entity_type} {{
            id: '{entity_data['id']}',
            text: '{entity_text_escaped}',
            type: '{entity_type}',
            document_count: {len(entity_data['documents'])},
            avg_confidence: {avg_conf:.3f}
        }})
        """
        cypher_statements.append(cypher)
    
    print(f"  Created {len(entity_map)} unique entities")
    
    # 4. Create document-entity relationships
    print("  Creating document-entity relationships...")
    for doc_id, doc in analyzer.documents.items():
        for entity in doc.entities:
            entity_text = entity.get('text', '')
            entity_type = entity.get('type', 'unknown')
            entity_key = (entity_type, entity_text.lower())
            
            if entity_key in entity_map:
                eid = entity_map[entity_key]['id']
                confidence = entity.get('confidence', 0.8)
                source = entity.get('source', 'unknown')
                
                cypher = f"""
                MATCH (d:Document {{id: '{doc_id}'}}),
                      (e:Entity {{id: '{eid}'}})
                CREATE (d)-[:MENTIONS {{
                    confidence: {confidence:.3f},
                    source: '{source}'
                }}]->(e)
                """
                cypher_statements.append(cypher)
    
    # 5. Create document relationships
    print(f"  Creating {len(analyzer.relationships)} document relationships...")
    for rel in analyzer.relationships:
        rel_type = rel.relationship_type.replace('-', '_').replace(' ', '_')
        evidence_sample = json.dumps(rel.evidence[:1] if rel.evidence else [])
        
        cypher = f"""
        MATCH (d1:Document {{id: '{rel.source_id}'}}),
              (d2:Document {{id: '{rel.target_id}'}})
        CREATE (d1)-[r:{rel_type} {{
            confidence: {rel.confidence:.3f},
            evidence: {evidence_sample}
        }}]->(d2)
        """
        cypher_statements.append(cypher)
    
    # 6. Create cluster nodes
    if analyzer.document_clusters:
        print(f"  Creating {len(analyzer.document_clusters)} cluster nodes...")
        for cluster_id, doc_ids in analyzer.document_clusters.items():
            cypher = f"""
            CREATE (c:Cluster {{
                id: '{cluster_id}',
                size: {len(doc_ids)},
                document_count: {len(doc_ids)}
            }})
            """
            cypher_statements.append(cypher)
            
            # Link documents to cluster
            for doc_id in doc_ids:
                cypher = f"""
                MATCH (d:Document {{id: '{doc_id}'}}),
                      (c:Cluster {{id: '{cluster_id}'}})
                CREATE (d)-[:BELONGS_TO]->(c)
                """
                cypher_statements.append(cypher)
    
    # 7. Add conflict nodes (if available)
    if hasattr(analyzer, 'conflicts') and analyzer.conflicts:
        print(f"  Creating {len(analyzer.conflicts)} conflict nodes...")
        for idx, conflict in enumerate(analyzer.conflicts, 1):
            conflict_id = f"CONFLICT-{idx:04d}"
            description_escaped = json.dumps(conflict.description)[1:-1]
            evidence_json = json.dumps(conflict.evidence[:2])
            
            cypher = f"""
            CREATE (cf:Conflict {{
                id: '{conflict_id}',
                type: '{conflict.type}',
                severity: '{conflict.severity}',
                description: '{description_escaped}',
                confidence: {conflict.confidence:.3f},
                detected_by: '{conflict.detected_by}',
                evidence: {evidence_json}
            }})
            """
            cypher_statements.append(cypher)
            
            # Link conflict to documents
            cypher = f"""
            MATCH (d1:Document {{id: '{conflict.doc1_id}'}}),
                  (d2:Document {{id: '{conflict.doc2_id}'}}),
                  (cf:Conflict {{id: '{conflict_id}'}})
            CREATE (cf)-[:INVOLVES]->(d1),
                   (cf)-[:INVOLVES]->(d2)
            """
            cypher_statements.append(cypher)
    
    # Save to file
    output_file = output_dir / "knowledge_graph.cypher"
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write('\n\n'.join(cypher_statements))
    
    print(f"\n  ✓ Generated {len(cypher_statements)} Cypher statements")
    print(f"  ✓ Saved to: {output_file}")
    
    # Also generate Neo4j import script
    import_script = generate_neo4j_import_script(output_file)
    import_script_path = output_dir / "import_to_neo4j.sh"
    with open(import_script_path, 'w', encoding='utf-8') as f:
        f.write(import_script)
    
    print(f"  ✓ Import script: {import_script_path}")
    
    return {
        'cypher_file': str(output_file),
        'import_script': str(import_script_path),
        'statement_count': len(cypher_statements),
        'document_nodes': len(analyzer.documents),
        'entity_nodes': len(entity_map),
        'relationships': len(analyzer.relationships),
        'clusters': len(analyzer.document_clusters) if analyzer.document_clusters else 0
    }


def generate_neo4j_import_script(cypher_file: Path) -> str:
    """Generate shell script to import Cypher into Neo4j"""
    
    script = f"""#!/bin/bash
# Neo4j Knowledge Graph Import Script
# Generated automatically - imports knowledge graph into Neo4j

echo "======================================"
echo "Neo4j Knowledge Graph Import"
echo "======================================"

# Check if cypher-shell is available
if ! command -v cypher-shell &> /dev/null
then
    echo "ERROR: cypher-shell not found"
    echo "Please install Neo4j or ensure cypher-shell is in PATH"
    exit 1
fi

# Set Neo4j connection (update these if needed)
NEO4J_URI="${{NEO4J_URI:-bolt://localhost:7687}}"
NEO4J_USER="${{NEO4J_USER:-neo4j}}"
NEO4J_PASSWORD="${{NEO4J_PASSWORD:-password}}"

echo ""
echo "Connecting to Neo4j at $NEO4J_URI"
echo ""

# Clear existing graph (CAUTION!)
read -p "Clear existing graph data? (y/N) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]
then
    echo "Clearing existing graph..."
    cypher-shell -a "$NEO4J_URI" -u "$NEO4J_USER" -p "$NEO4J_PASSWORD" \\
        "MATCH (n) DETACH DELETE n"
    echo "✓ Graph cleared"
fi

echo ""
echo "Importing knowledge graph from {cypher_file.name}..."
echo ""

# Import Cypher file
cypher-shell -a "$NEO4J_URI" -u "$NEO4J_USER" -p "$NEO4J_PASSWORD" \\
    --file "{cypher_file.name}"

if [ $? -eq 0 ]; then
    echo ""
    echo "======================================"
    echo "✓ Import successful!"
    echo "======================================"
    echo ""
    echo "Open Neo4j Browser to explore:"
    echo "  http://localhost:7474"
    echo ""
    echo "Example queries:"
    echo "  # View all documents"
    echo "  MATCH (d:Document) RETURN d LIMIT 25"
    echo ""
    echo "  # View document relationships"
    echo "  MATCH (d1:Document)-[r]->(d2:Document) RETURN d1, r, d2 LIMIT 50"
    echo ""
    echo "  # View entities"
    echo "  MATCH (d:Document)-[:MENTIONS]->(e:Entity)"
    echo "  RETURN e.text, e.type, count(d) as doc_count"
    echo "  ORDER BY doc_count DESC LIMIT 20"
    echo ""
    echo "  # View conflicts"
    echo "  MATCH (cf:Conflict)-[:INVOLVES]->(d:Document)"
    echo "  RETURN cf, d"
    echo ""
else
    echo ""
    echo "✗ Import failed"
    echo "Check error messages above"
    exit 1
fi
"""
    
    return script


async def run_knowledge_graph(
    output_directory: str,
    force_rerun: bool = False
):
    """
    Run knowledge graph construction phase
    
    Args:
        output_directory: Path to output directory
        force_rerun: If True, rerun even if phase already completed
    """
    
    output_dir = Path(output_directory)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run previous phases first.")
    
    # Check prerequisites
    required_phases = ["00_preprocessing", "03_baseline_extraction"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("08_knowledge_graph") and not force_rerun:
        logger.info("Knowledge graph phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("08_knowledge_graph")
    
    print(f"\n{'='*80}")
    print("PHASE 08: KNOWLEDGE GRAPH CONSTRUCTION")
    print(f"{'='*80}\n")
    
    state_manager.mark_phase_started("08_knowledge_graph")
    
    try:
        # Load dependencies
        print("Loading checkpoints...")
        
        # Try enriched documents first, fall back to baseline
        documents = state_manager.load_checkpoint("documents_enriched")
        if documents is None:
            documents = state_manager.load_checkpoint("documents_with_baseline")
        
        if documents is None:
            raise RuntimeError("Documents checkpoint not found")
        
        print(f"  ✓ Loaded {len(documents)} documents")
        
        # Load optional components
        conflicts = state_manager.load_checkpoint("conflicts")
        
        # Create analyzer instance
        analyzer = DistributedDocumentAnalyzer(source_directory=state.source_directory)
        analyzer.documents = documents
        analyzer.relationships = []
        analyzer.document_clusters = {}
        
        # Add conflicts if available
        if conflicts:
            analyzer.conflicts = conflicts
            print(f"  ✓ Loaded {len(conflicts)} conflicts")
        
        # Build simple relationships from cross-references
        print("\nDiscovering basic relationships...")
        for doc_id, doc in documents.items():
            for ref in doc.references:
                # Check if referenced document exists
                ref_found = None
                for other_id, other_doc in documents.items():
                    if ref.upper() in other_doc.filename.upper():
                        ref_found = other_id
                        break
                
                if ref_found:
                    rel = DocumentRelationship(
                        source_id=doc_id,
                        target_id=ref_found,
                        relationship_type="REFERENCES",
                        confidence=0.95,
                        evidence=[f"Reference found in {doc.filename}"]
                    )
                    analyzer.relationships.append(rel)
        
        print(f"  ✓ Found {len(analyzer.relationships)} cross-reference relationships")
        
        # Build knowledge graph
        graph_data = await build_knowledge_graph(analyzer, output_dir)
        
        # Update metrics
        metrics.end_phase("08_knowledge_graph")
        
        # Save metrics
        metrics_path = output_dir / "08_knowledge_graph_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'cypher_file': graph_data['cypher_file'],
            'document_nodes': graph_data['document_nodes'],
            'entity_nodes': graph_data['entity_nodes'],
            'relationships': graph_data['relationships'],
            'clusters': graph_data['clusters'],
            'statement_count': graph_data['statement_count']
        }
        
        state_manager.mark_phase_completed("08_knowledge_graph", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 08 COMPLETE")
        print(f"{'='*80}")
        print(f"Document nodes: {graph_data['document_nodes']}")
        print(f"Entity nodes: {graph_data['entity_nodes']}")
        print(f"Relationships: {graph_data['relationships']}")
        print(f"Cypher statements: {graph_data['statement_count']}")
        print(f"\nOutput files:")
        print(f"  Cypher: {graph_data['cypher_file']}")
        print(f"  Import script: {graph_data['import_script']}")
        print(f"\nTo import into Neo4j:")
        print(f"  1. Start Neo4j Desktop or Server")
        print(f"  2. Run: bash {output_dir / 'import_to_neo4j.sh'}")
        print(f"  3. Or: cypher-shell < {output_dir / 'knowledge_graph.cypher'}")
        print(f"\nNext phase: 09_generate_reports.py")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Knowledge graph phase failed: {e}", exc_info=True)
        metrics.end_phase("08_knowledge_graph")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 08: Knowledge Graph Construction")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_knowledge_graph(
        output_directory=args.output_directory,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

