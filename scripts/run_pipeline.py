"""
Pipeline Orchestrator v2.0
Runs all pipeline phases in sequence or individual phases on demand

Phase Order:
    00: Preprocessing
    01: Interactive Engagement (NEW: Moved before schema)
    02: Schema Discovery
    03: Baseline Extraction
    04: LLM Enrichment
    05: Artifact Creation
    06: Vector Population
    07: Knowledge Graph (RENAMED: Was 08)
    08: Generate Reports (RENAMED: Was 09)
    09: Conflict Detection (RENAMED: Was 07)

Usage:
    # Run all phases
    python run_pipeline.py --source path/to/documents
    
    # Run phases up to phase 02 (schema discovery)
    python run_pipeline.py --source path/to/documents --stop-after phase_02_schema_discovery
    
    # Run specific phase
    python run_pipeline.py --source path/to/documents --phase phase_03_baseline_extraction
    
    # Resume from checkpoint
    python run_pipeline.py --source path/to/documents --resume
    
    # Force rerun all
    python run_pipeline.py --source path/to/documents --force-all
    
    # Apply clarifications to phase 01 (interactive engagement)
    python run_pipeline.py --source path/to/documents --phase phase_01_interactive_engagement --clarifications path/to/clarification_questions.json
"""

import asyncio
import sys
import argparse
import logging
from pathlib import Path
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.utils.user_prompts import UserPrompts

# Import phase runners
import importlib

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


PHASES = [
    ("phase_00_preprocessing", "run_preprocessing"),
    ("phase_01_interactive_engagement", "run_interactive_engagement"),  # SWAPPED: Interactive before schema
    ("phase_02_schema_discovery", "run_schema_discovery"),              # SWAPPED: Schema after interactive
    ("phase_03_baseline_extraction", "run_baseline_extraction"),
    ("phase_04_llm_enrichment", "run_llm_enrichment"),
    ("phase_05_artifact_creation", "run_artifact_creation"),
    ("phase_06_vector_population", "run_vector_population"),            # Populate vector DB for PGPT
    ("phase_07_knowledge_graph", "run_knowledge_graph"),                # RENAMED: Was phase_08
    ("phase_08_generate_reports", "run_generate_reports"),              # RENAMED: Was phase_09
    ("phase_09_conflict_detection", "run_conflict_detection"),          # RENAMED: Was phase_07
]


async def run_phase(phase_module: str, phase_function: str, **kwargs):
    """Run a single phase"""
    
    try:
        # Import phase module from src.pipeline
        full_module_path = f"src.pipeline.{phase_module}"
        module = importlib.import_module(full_module_path)
        
        # Get runner function
        runner = getattr(module, phase_function)
        
        # Run phase
        logger.info(f"Calling {phase_function} with args: source_directory={kwargs.get('source_directory', 'N/A')}, output_directory={kwargs.get('output_directory', 'N/A')}")
        await runner(**kwargs)
        
        return True
    
    except Exception as e:
        logger.error(f"Phase {phase_module} failed: {e}", exc_info=True)
        return False


async def run_all_phases(
    source_directory: str,
    output_directory: str = None,
    resume: bool = False,
    force_all: bool = False,
    config: dict = None,
    stop_after: str = None,
    non_interactive: bool = False
):
    """Run all pipeline phases in sequence (or until stop_after phase)"""
    
    start_time = datetime.now()
    
    print(f"\n{'='*80}")
    print("DOCUMENT ANALYSIS PIPELINE")
    print(f"{'='*80}")
    print(f"Started: {start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Source: {source_directory}")
    print(f"Mode: {'Resume' if resume else 'Force All' if force_all else 'Normal'}")
    if stop_after:
        print(f"Stop After: {stop_after}")
    if non_interactive:
        print(f"Non-Interactive: Yes (auto-skip prompts)")
    print(f"{'='*80}\n")
    
    # Setup output directory
    if output_directory is None:
        output_directory = Path(source_directory) / "analysis_output"
    
    output_dir = Path(output_directory)
    output_dir.mkdir(exist_ok=True, parents=True)
    
    # Load state manager
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        state = state_manager.initialize_state(source_directory)
    
    # Get config from dict or use defaults
    config = config or {}
    
    # Run phases
    phases_run = 0
    phases_skipped = 0
    phases_failed = 0
    
    for phase_module, phase_function in PHASES:
        phase_name = phase_module.replace("_", " ").title()
        
        # Check if should run
        if resume and state_manager.is_phase_completed(phase_module):
            print(f"[SKIP] {phase_name} (already completed)")
            phases_skipped += 1
            continue
        
        # Use force_all for consistency with both --force and --force-all
        force_rerun = force_all
        
        # INVALIDATION CHECK: Warn if rerunning will invalidate downstream phases
        if force_rerun and state_manager.is_phase_completed(phase_module):
            # Check for invalidation
            invalidation_info = state_manager.check_invalidation(phase_module)
            
            if invalidation_info['will_invalidate']:
                # Warn user about invalidation
                choice = UserPrompts.warn_invalidation(
                    phase_name=phase_module,
                    affected_phases=invalidation_info['completed_affected'],
                    non_interactive=non_interactive
                )
                
                if choice == 'cancel':
                    print("\n❌ Pipeline cancelled to preserve checkpoints.")
                    print("   To proceed anyway, rerun with --force-all\n")
                    return False
                
                # User approved - invalidate downstream phases
                invalidated = state_manager.invalidate_downstream(phase_module)
                UserPrompts.display_invalidation_summary(invalidated)
        
        # Build kwargs for phase
        kwargs = {
            'output_directory': str(output_dir),
            'force_rerun': force_rerun
        }
        
        # Add phase-specific config
        if phase_module == "phase_00_preprocessing":
            kwargs['source_directory'] = source_directory
        
        elif phase_module == "01_schema_discovery":
            kwargs['sample_size'] = config.get('schema_sample_size', 50)
            kwargs['depth'] = config.get('schema_depth', 'comprehensive')
        
        elif phase_module == "02_interactive_engagement":
            kwargs['interactive_mode'] = config.get('interactive_mode', True)
            kwargs['clarifications_file'] = config.get('clarifications_file')
        
        elif phase_module == "phase_04_llm_enrichment":
            kwargs['batch_size'] = config.get('llm_batch_size', 10)
            kwargs['max_batches'] = config.get('llm_max_batches')
        
        elif phase_module == "phase_06_vector_population":
            kwargs['batch_size'] = config.get('vector_batch_size', 50)
            kwargs['chunk_size'] = config.get('chunk_size', 1000)
            kwargs['chunk_overlap'] = config.get('chunk_overlap', 200)
        
        elif phase_module == "phase_09_conflict_detection":
            kwargs['use_llm'] = config.get('conflict_use_llm', True)
        
        # GATEKEEPING: Prompt before optional phases
        if phase_module == "phase_01_interactive_engagement":
            # Check if we just completed phase 00
            if state_manager.is_phase_completed("phase_00_preprocessing"):
                # Prompt user about interactive session
                run_interactive = UserPrompts.prompt_interactive_session(non_interactive=non_interactive)
                
                if not run_interactive:
                    # Skip phase 01
                    print(f"[SKIP] {phase_name} (user declined)")
                    phases_skipped += 1
                    continue
        
        elif phase_module == "phase_09_conflict_detection":
            # Get document count for time estimate
            doc_count = 0
            try:
                docs = state_manager.load_checkpoint("documents")
                doc_count = len(docs) if docs else 0
            except:
                pass
            
            # Prompt user about conflict detection
            run_conflict = UserPrompts.prompt_conflict_detection(
                non_interactive=non_interactive,
                documents_count=doc_count
            )
            
            if not run_conflict:
                # Skip phase 09
                print(f"[SKIP] {phase_name} (user declined)")
                phases_skipped += 1
                continue
        
        # Run phase
        print(f"\n[RUN] {phase_name}")
        success = await run_phase(phase_module, phase_function, **kwargs)
        
        if success:
            phases_run += 1
            
            # Check if we should stop after this phase
            if stop_after and (phase_module == stop_after or phase_module.replace("phase_", "") == stop_after.replace("phase_", "")):
                print(f"\n{'='*80}")
                print(f"✓ Stopping after {phase_name} as requested")
                print(f"{'='*80}\n")
                break
        else:
            phases_failed += 1
            logger.error(f"Phase {phase_name} failed. Pipeline stopped.")
            break
    
    # Final summary
    end_time = datetime.now()
    duration = end_time - start_time
    
    print(f"\n{'='*80}")
    print("PIPELINE SUMMARY")
    print(f"{'='*80}")
    print(f"Completed: {end_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Duration: {duration}")
    print(f"\nPhases:")
    print(f"  Completed: {phases_run}")
    print(f"  Skipped: {phases_skipped}")
    print(f"  Failed: {phases_failed}")
    
    if phases_failed == 0:
        print(f"\n✓ Pipeline completed successfully!")
    else:
        print(f"\n✗ Pipeline failed")
    
    print(f"\nOutput directory: {output_dir}")
    
    # Print state
    state_manager.print_status()
    
    print(f"{'='*80}\n")
    
    return phases_failed == 0


async def run_single_phase(
    phase_name: str,
    source_directory: str,
    output_directory: str = None,
    force: bool = False,
    **phase_kwargs
):
    """Run a single phase by name"""
    
    # Find phase
    phase_module = None
    phase_function = None
    
    for module, function in PHASES:
        if module == phase_name or module.replace("_", "") == phase_name.replace("_", ""):
            phase_module = module
            phase_function = function
            break
    
    if phase_module is None:
        print(f"Error: Phase '{phase_name}' not found")
        print(f"Available phases: {', '.join([p[0] for p in PHASES])}")
        return False
    
    # Setup output directory
    if output_directory is None:
        output_directory = Path(source_directory) / "analysis_output"
    
    output_dir = Path(output_directory)
    output_dir.mkdir(exist_ok=True, parents=True)
    
    # Check for invalidation if forcing rerun
    if force:
        state_manager = PipelineStateManager(output_dir)
        state = state_manager.load_state()
        
        if state and state_manager.is_phase_completed(phase_module):
            invalidation_info = state_manager.check_invalidation(phase_module)
            
            if invalidation_info['will_invalidate']:
                # Warn user about invalidation
                choice = UserPrompts.warn_invalidation(
                    phase_name=phase_module,
                    affected_phases=invalidation_info['completed_affected'],
                    non_interactive=False  # Single phase runs are always interactive
                )
                
                if choice == 'cancel':
                    print("\n❌ Phase cancelled to preserve checkpoints.\n")
                    return False
                
                # User approved - invalidate downstream phases
                invalidated = state_manager.invalidate_downstream(phase_module)
                UserPrompts.display_invalidation_summary(invalidated)
    
    # Build kwargs
    kwargs = {
        'output_directory': str(output_directory),
        'force_rerun': force,
        **phase_kwargs
    }
    
    # Add source_directory for phase 00
    if phase_module == "00_setup_and_preprocessing":
        kwargs['source_directory'] = source_directory
    
    # Run phase
    print(f"\nRunning phase: {phase_module}\n")
    success = await run_phase(phase_module, phase_function, **kwargs)
    
    if success:
        print(f"\n✓ Phase {phase_module} completed successfully\n")
    else:
        print(f"\n✗ Phase {phase_module} failed\n")
    
    return success


def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(
        description="Document Analysis Pipeline Orchestrator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run all phases
  python run_pipeline.py --source C:/path/to/documents
  
  # Run phases up to phase 02 only (schema discovery)
  python run_pipeline.py --source C:/path/to/documents --stop-after phase_02_schema_discovery
  
  # Resume from checkpoint
  python run_pipeline.py --source C:/path/to/documents --resume
  
  # Run specific phase
  python run_pipeline.py --source C:/path/to/documents --phase 03_baseline_extraction
  
  # Force rerun all phases
  python run_pipeline.py --source C:/path/to/documents --force-all
  
  # Apply clarifications to phase 01 (interactive engagement)
  python run_pipeline.py --source C:/path/to/documents --phase phase_01_interactive_engagement --clarifications output/clarification_questions.json
  
  # Run in non-interactive mode (auto-skip optional prompts)
  python run_pipeline.py --source C:/path/to/documents --non-interactive

Available phases (in execution order):
  phase_00_preprocessing
  phase_01_interactive_engagement  (SWAPPED: Now before schema discovery)
  phase_02_schema_discovery        (SWAPPED: Now after interactive engagement)
  phase_03_baseline_extraction
  phase_04_llm_enrichment
  phase_05_artifact_creation
  phase_06_vector_population       (Populates PGPT vector database)
  phase_07_knowledge_graph         (RENAMED: Was phase_08)
  phase_08_generate_reports        (RENAMED: Was phase_09)
  phase_09_conflict_detection      (RENAMED: Was phase_07)
        """
    )
    
    parser.add_argument(
        "--source",
        required=True,
        help="Path to source directory containing documents"
    )
    
    parser.add_argument(
        "--output",
        help="Path to output directory (default: source/analysis_output)"
    )
    
    parser.add_argument(
        "--phase",
        help="Run specific phase only (e.g., 03_baseline_extraction)"
    )
    
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Resume from last completed phase"
    )
    
    parser.add_argument(
        "--force-all",
        action="store_true",
        help="Force rerun all phases from scratch"
    )
    
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun single phase (use with --phase)"
    )
    
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Run in non-interactive mode (auto-skip optional prompts)"
    )
    
    # Configuration options
    parser.add_argument(
        "--schema-sample-size",
        type=int,
        default=50,
        help="Sample size for schema discovery (default: 50)"
    )
    
    parser.add_argument(
        "--llm-batch-size",
        type=int,
        default=10,
        help="Batch size for LLM enrichment (default: 10)"
    )
    
    parser.add_argument(
        "--no-interactive",
        action="store_true",
        help="Disable interactive engagement"
    )
    
    parser.add_argument(
        "--clarifications",
        help="Path to clarifications JSON file (for phase 01_interactive_engagement)"
    )
    
    parser.add_argument(
        "--stop-after",
        help="Stop pipeline after specified phase (e.g., phase_02_schema_discovery or 02_schema_discovery)"
    )
    
    args = parser.parse_args()
    
    # Build config
    config = {
        'schema_sample_size': args.schema_sample_size,
        'llm_batch_size': args.llm_batch_size,
        'interactive_mode': not args.no_interactive,
        'clarifications_file': args.clarifications
    }
    
    # Run pipeline
    if args.phase:
        # Run single phase
        phase_kwargs = {}
        # Add clarifications_file for phase 01 (interactive engagement)
        if args.phase in ['01_interactive_engagement', 'phase_01_interactive_engagement']:
            phase_kwargs['clarifications_file'] = args.clarifications
        
        success = asyncio.run(run_single_phase(
            phase_name=args.phase,
            source_directory=args.source,
            output_directory=args.output,
            force=args.force,
            **phase_kwargs
        ))
    else:
        # Run all phases
        success = asyncio.run(run_all_phases(
            source_directory=args.source,
            output_directory=args.output,
            resume=args.resume,
            force_all=args.force_all or args.force,  # Accept both --force and --force-all
            config=config,
            stop_after=args.stop_after,
            non_interactive=args.non_interactive
        ))
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

