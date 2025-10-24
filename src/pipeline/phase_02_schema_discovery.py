"""
Phase 01: Schema Discovery
- Analyze corpus to discover taxonomy
- LLM-driven entity type identification
- Generate taxonomy from actual corpus content
- Save discovered schema for use in extraction

This phase uses LLM to understand the corpus and build an intelligent taxonomy.
"""

import asyncio
import logging
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.core.schema_discovery import CorpusSchemaDiscovery
from src.core.document_processor import DistributedDocumentAnalyzer
from src.utils.metrics_tracker import AnalysisMetrics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_schema_discovery(
    output_directory: str,
    sample_size: int = 50,
    depth: str = 'comprehensive',
    force_rerun: bool = False
):
    """
    Run schema discovery phase
    
    Args:
        output_directory: Path to output directory
        sample_size: Number of documents to sample for analysis
        depth: Analysis depth ('quick', 'moderate', 'comprehensive')
        force_rerun: If True, rerun even if phase already completed
    """
    
    output_dir = Path(output_directory)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run 00_setup_and_preprocessing.py first.")
    
    # Check prerequisites
    if not state_manager.is_phase_completed("00_preprocessing"):
        raise RuntimeError("Preprocessing phase not completed. Run 00_preprocessing.py first.")
    
    if not state_manager.is_phase_completed("01_interactive_engagement"):
        logger.warning("Interactive engagement not completed. Schema discovery will proceed with default assumptions.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("02_schema_discovery") and not force_rerun:
        logger.info("Schema discovery phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("02_schema_discovery")
    
    print(f"\n{'='*80}")
    print("PHASE 02: SCHEMA DISCOVERY")
    print(f"{'='*80}")
    print(f"Sample Size: {sample_size} documents")
    print(f"Analysis Depth: {depth}")
    print()
    
    state_manager.mark_phase_started("02_schema_discovery")
    
    try:
        # Load documents from checkpoint
        print("Loading documents from checkpoint...")
        documents = state_manager.load_checkpoint("documents")
        if documents is None:
            raise RuntimeError("Documents checkpoint not found")
        
        # Create analyzer instance and populate it
        analyzer = DistributedDocumentAnalyzer(source_directory=state.source_directory)
        analyzer.documents = documents
        print(f"  ✓ Loaded {len(documents)} documents")
        
        # Load corpus knowledge from phase 02 if available
        corpus_knowledge = state_manager.load_checkpoint("corpus_knowledge")
        if corpus_knowledge:
            print(f"  ✓ Loaded corpus knowledge from interactive engagement")
            print(f"    Purpose: {corpus_knowledge.corpus_purpose or 'Not specified'}")
            print(f"    Domain: {corpus_knowledge.domain or 'Not specified'}")
            print(f"    Clarifications provided: {len(corpus_knowledge.clarifications)}")
        else:
            print("  ℹ No corpus knowledge available (Phase 02 not completed)")
        
        # Initialize schema discovery
        schema_discovery = CorpusSchemaDiscovery(
            analyzer=analyzer,
            llm_caller=analyzer,  # Analyzer has LLM methods
            corpus_knowledge=corpus_knowledge  # Pass context from phase 02
        )
        
        # Run schema discovery
        discovered_schema = await schema_discovery.discover_schema_from_corpus(
            sample_size=sample_size,
            depth=depth
        )
        
        # Export schema
        schema_path = output_dir / "discovered_schema.json"
        schema_discovery.export_schema_to_file(str(schema_path))
        
        # Save checkpoint
        state_manager.save_checkpoint("schema", discovered_schema)
        state_manager.save_checkpoint("schema_discovery", schema_discovery)
        
        # Update metrics
        if discovered_schema.departments:
            metrics.taxonomy_terms = len(discovered_schema.departments)
        metrics.schema_iterations = 1
        metrics.end_phase("01_schema_discovery")
        
        # Save metrics
        metrics_path = output_dir / "01_schema_discovery_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'departments_discovered': len(discovered_schema.departments),
            'document_types_discovered': len(discovered_schema.document_types),
            'entity_types_discovered': len(discovered_schema.entity_types),
            'relationship_patterns': len(discovered_schema.relationship_patterns),
            'confidence': discovered_schema.discovery_confidence,
            'schema_path': str(schema_path)
        }
        
        state_manager.mark_phase_completed("02_schema_discovery", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 02 COMPLETE")
        print(f"{'='*80}")
        print(f"Departments discovered: {len(discovered_schema.departments)}")
        print(f"Document types discovered: {len(discovered_schema.document_types)}")
        print(f"Entity types discovered: {len(discovered_schema.entity_types)}")
        print(f"Discovery confidence: {discovered_schema.discovery_confidence:.2f}")
        print(f"Schema saved to: {schema_path}")
        print(f"\nNext phase: 03_baseline_extraction.py")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Schema discovery phase failed: {e}", exc_info=True)
        metrics.end_phase("02_schema_discovery")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 01: Schema Discovery")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=50,
        help="Number of documents to sample for analysis (default: 50)"
    )
    parser.add_argument(
        "--depth",
        choices=['quick', 'moderate', 'comprehensive'],
        default='comprehensive',
        help="Analysis depth (default: comprehensive)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_schema_discovery(
        output_directory=args.output_directory,
        sample_size=args.sample_size,
        depth=args.depth,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

