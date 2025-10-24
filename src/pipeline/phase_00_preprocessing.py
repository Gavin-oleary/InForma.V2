"""
Phase 00: Setup and Preprocessing
- Scan source directory for documents
- Extract content from all document types
- Basic metadata extraction from filenames
- Save document collection to checkpoint

This phase creates the foundation for all subsequent analysis.
"""

import asyncio
import logging
from pathlib import Path
from typing import Dict, List
import sys

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.core.document_processor import Document, DistributedDocumentAnalyzer
from src.utils.state_manager import PipelineStateManager
from src.utils.metrics_tracker import AnalysisMetrics

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_preprocessing(
    source_directory: str,
    output_directory: str = None,
    force_rerun: bool = False
):
    """
    Run preprocessing phase
    
    Args:
        source_directory: Path to directory containing documents
        output_directory: Path to output directory (defaults to source_dir/analysis_output)
        force_rerun: If True, rerun even if phase already completed
    """
    
    # Setup paths
    source_dir = Path(source_directory)
    if not source_dir.exists():
        raise ValueError(f"Source directory not found: {source_directory}")
    
    if output_directory is None:
        output_directory = source_dir / "analysis_output"
    output_dir = Path(output_directory)
    output_dir.mkdir(exist_ok=True, parents=True)
    
    # Initialize state manager
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        state = state_manager.initialize_state(str(source_dir))
    
    # Check if phase already completed
    if state_manager.is_phase_completed("00_preprocessing") and not force_rerun:
        logger.info("Preprocessing phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("00_preprocessing")
    
    print(f"\n{'='*80}")
    print("PHASE 00: SETUP AND PREPROCESSING")
    print(f"{'='*80}")
    print(f"Source Directory: {source_dir}")
    print(f"Output Directory: {output_dir}")
    print(f"Force Rerun: {force_rerun}")
    print()
    
    state_manager.mark_phase_started("00_preprocessing")
    
    try:
        # Initialize analyzer
        analyzer = DistributedDocumentAnalyzer(
            source_directory=str(source_dir)
        )
        
        # Step 1: Discover and ingest documents
        print("\nStep 1: Discovering and ingesting documents...")
        await analyzer.discover_and_ingest_documents()
        
        total_docs = len(analyzer.documents)
        failed_docs = sum(1 for doc in analyzer.documents.values() if '[Error' in doc.content)
        
        print(f"  ✓ Discovered {total_docs} documents")
        print(f"  ✓ Successfully processed {total_docs - failed_docs} documents")
        if failed_docs > 0:
            print(f"  ⚠ Failed to process {failed_docs} documents")
        
        # Update state
        state.total_documents = total_docs
        state.documents_processed = total_docs - failed_docs
        state.documents_failed = failed_docs
        state_manager.save_state()
        
        # Step 2: Document type analysis
        print("\nStep 2: Analyzing document types...")
        doc_types = {}
        for doc in analyzer.documents.values():
            doc_types[doc.file_type] = doc_types.get(doc.file_type, 0) + 1
        
        for doc_type, count in sorted(doc_types.items()):
            print(f"  {doc_type}: {count} documents")
        
        # Step 3: Extract sections
        print("\nStep 3: Extracting document sections...")
        total_sections = sum(len(doc.sections) for doc in analyzer.documents.values())
        print(f"  ✓ Extracted {total_sections} sections from {total_docs} documents")
        
        # Step 4: Save checkpoint
        print("\nStep 4: Saving document collection checkpoint...")
        state_manager.save_checkpoint("documents", analyzer.documents)
        print(f"  ✓ Checkpoint saved")
        
        # Step 5: Compute observable corpus statistics
        print("\nStep 5: Computing observable corpus statistics...")
        from src.utils.corpus_stats import compute_basic_stats
        basic_stats = compute_basic_stats(list(analyzer.documents.values()))
        state_manager.save_checkpoint("basic_corpus_stats", basic_stats)
        print(f"  ✓ Computed stats for {total_docs} documents")
        print(f"    - File extensions: {len(basic_stats['file_extensions'])} types")
        print(f"    - Common prefixes: {len(basic_stats['filename_prefixes'])} patterns")
        print(f"    - Avg word count: {basic_stats['structural_elements']['avg_word_count']:.0f}")
        
        # Metrics
        metrics.documents_processed = total_docs
        metrics.documents_failed = failed_docs
        metrics.end_phase("00_preprocessing")
        
        # Save metrics
        metrics_path = output_dir / "00_preprocessing_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'total_documents': total_docs,
            'documents_processed': total_docs - failed_docs,
            'documents_failed': failed_docs,
            'document_types': doc_types,
            'total_sections': total_sections
        }
        
        state_manager.mark_phase_completed("00_preprocessing", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 00 COMPLETE")
        print(f"{'='*80}")
        print(f"Documents processed: {total_docs - failed_docs}/{total_docs}")
        print(f"Processing time: {metrics.phase_timings.get('00_preprocessing', 0):.1f}s")
        print(f"Output saved to: {output_dir}")
        print(f"\nNext phase: 01_interactive_engagement.py")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Preprocessing phase failed: {e}", exc_info=True)
        metrics.end_phase("00_preprocessing")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 00: Setup and Preprocessing")
    parser.add_argument(
        "source_directory",
        help="Path to directory containing documents"
    )
    parser.add_argument(
        "--output-directory",
        help="Path to output directory (default: source_dir/analysis_output)"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_preprocessing(
        source_directory=args.source_directory,
        output_directory=args.output_directory,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

