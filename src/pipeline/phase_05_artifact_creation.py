"""
Phase 05: Artifact Creation
- Create master index for fast lookups
- Build hierarchical ontology
- Generate domain glossary
- Create document relationship map
- Generate quality report and enrichment guide

These artifacts improve retrieval, understanding, and guide further enrichment.
"""

import asyncio
import logging
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.core.artifact_manager import ArtifactManager
from src.core.document_processor import DistributedDocumentAnalyzer
from src.utils.metrics_tracker import AnalysisMetrics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_artifact_creation(
    output_directory: str,
    force_rerun: bool = False
):
    """
    Run artifact creation phase
    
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
    required_phases = ["00_preprocessing", "01_schema_discovery", "03_baseline_extraction"]
    for phase in required_phases:
        if not state_manager.is_phase_completed(phase):
            raise RuntimeError(f"Required phase '{phase}' not completed.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("05_artifact_creation") and not force_rerun:
        logger.info("Artifact creation phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("05_artifact_creation")
    
    print(f"\n{'='*80}")
    print("PHASE 05: ARTIFACT CREATION")
    print(f"{'='*80}\n")
    
    state_manager.mark_phase_started("05_artifact_creation")
    
    try:
        # Load dependencies
        print("Loading checkpoints...")
        
        # Try enriched documents first, fall back to baseline
        documents = state_manager.load_checkpoint("documents_enriched")
        if documents is None:
            documents = state_manager.load_checkpoint("documents_with_baseline")
        
        schema_discovery = state_manager.load_checkpoint("schema_discovery")
        
        if documents is None or schema_discovery is None:
            raise RuntimeError("Required checkpoints not found")
        
        print(f"  ✓ Loaded {len(documents)} documents")
        
        # Create analyzer instance
        analyzer = DistributedDocumentAnalyzer(source_directory=state.source_directory)
        analyzer.documents = documents
        analyzer.relationships = []  # Will be populated by relationship discovery phase
        
        # Initialize artifact manager
        artifacts_dir = output_dir / "artifacts"
        artifact_manager = ArtifactManager(
            analyzer=analyzer,
            schema_discovery=schema_discovery,
            output_dir=artifacts_dir
        )
        
        # Create all artifacts
        await artifact_manager.create_all_artifacts(metrics=metrics)
        
        # Update metrics
        metrics.end_phase("05_artifact_creation")
        
        # Save metrics
        metrics_path = output_dir / "05_artifact_creation_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Save checkpoint
        state_manager.save_checkpoint("artifact_manager", artifact_manager)
        
        # Mark phase complete
        phase_data = {
            'artifacts_created': len(metrics.artifacts_created),
            'artifacts_dir': str(artifacts_dir),
            'artifact_list': metrics.artifacts_created
        }
        
        state_manager.mark_phase_completed("05_artifact_creation", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 05 COMPLETE")
        print(f"{'='*80}")
        print(f"Artifacts created: {len(metrics.artifacts_created)}")
        print(f"Artifacts directory: {artifacts_dir}")
        print(f"\nNext phase: 06_relationship_discovery.py")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Artifact creation phase failed: {e}", exc_info=True)
        metrics.end_phase("05_artifact_creation")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 05: Artifact Creation")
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
    
    await run_artifact_creation(
        output_directory=args.output_directory,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

