"""
Phase 02: Interactive Engagement
- LLM analyzes corpus and generates clarification questions
- User can answer questions to improve analysis
- Refine schema based on user input
- Export questions for review

This phase allows LLM to ask clarifying questions to improve understanding.
"""

import asyncio
import logging
from pathlib import Path
import sys

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.state_manager import PipelineStateManager
from src.core.llm_engagement import InteractiveLLMEngagement  # Legacy for clarifications file support
from src.core.interactive_session import InteractiveSession  # New interactive session
from src.core.document_processor import DistributedDocumentAnalyzer
from src.utils.metrics_tracker import AnalysisMetrics

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def run_interactive_engagement(
    output_directory: str,
    interactive_mode: bool = True,
    clarifications_file: str = None,
    force_rerun: bool = False
):
    """
    Run interactive engagement phase
    
    Args:
        output_directory: Path to output directory
        interactive_mode: If True, present questions interactively
        clarifications_file: Path to file with user answers (if re-running)
        force_rerun: If True, rerun even if phase already completed
    """
    
    output_dir = Path(output_directory)
    
    # Load state
    state_manager = PipelineStateManager(output_dir)
    state = state_manager.load_state()
    
    if state is None:
        raise RuntimeError("Pipeline state not found. Run previous phases first.")
    
    # Check prerequisites
    if not state_manager.is_phase_completed("00_preprocessing"):
        raise RuntimeError("Preprocessing phase not completed. Run 00_preprocessing.py first.")
    
    # Check if phase already completed
    if state_manager.is_phase_completed("01_interactive_engagement") and not force_rerun and not clarifications_file:
        logger.info("Interactive engagement phase already completed. Use --force to rerun.")
        return
    
    # Initialize metrics
    metrics = AnalysisMetrics()
    metrics.start_phase("01_interactive_engagement")
    
    print(f"\n{'='*80}")
    print("PHASE 01: INTERACTIVE ENGAGEMENT")
    print(f"{'='*80}")
    print(f"Interactive Mode: {interactive_mode}")
    print(f"Clarifications File: {clarifications_file or 'None'}")
    print()
    
    state_manager.mark_phase_started("01_interactive_engagement")
    
    try:
        # Load dependencies
        print("Loading checkpoints...")
        documents = state_manager.load_checkpoint("documents")
        
        if documents is None:
            raise RuntimeError("Documents checkpoint not found. Run phase 00 first.")
        
        # Create analyzer instance
        analyzer = DistributedDocumentAnalyzer(source_directory=state.source_directory)
        analyzer.documents = documents
        
        # Initialize interactive engagement
        engagement = InteractiveLLMEngagement(
            analyzer=analyzer,
            llm_caller=analyzer,
            interactive_mode=interactive_mode
        )
        
        # Load clarifications if provided
        if clarifications_file:
            print(f"\nLoading clarifications from {clarifications_file}...")
            engagement.load_clarifications_from_file(clarifications_file)
            
            # Generate follow-up questions based on answers
            sample_docs = list(documents.values())[:20]
            new_questions = await engagement.generate_followup_questions(
                sample_documents=sample_docs,
                refined_schema=None  # Schema doesn't exist yet, will be created in phase 01
            )
            
            # Export questions (both answered and new ones)
            questions_path = output_dir / "clarification_questions.json"
            engagement.export_questions(str(questions_path))
            
            if new_questions > 0:
                print(f"\n{'='*80}")
                print(f"⚠ NEW QUESTIONS GENERATED")
                print(f"{'='*80}")
                print(f"{new_questions} new follow-up questions have been added.")
                print(f"Please review and answer them in:")
                print(f"  {questions_path}")
                print(f"\nThen re-run with:")
                print(f"  --phase phase_01_interactive_engagement --clarifications {questions_path}")
            else:
                print(f"\n{'='*80}")
                print(f"✓ CLARIFICATION COMPLETE")
                print(f"{'='*80}")
                print("No additional questions needed. Ready to proceed with schema discovery.")
        else:
            # Initial corpus understanding (no schema yet - phase 01 hasn't run)
            sample_docs = list(documents.values())[:20]
            corpus_knowledge = await engagement.initial_corpus_understanding(
                sample_documents=sample_docs,
                discovered_schema=None  # Schema will be created in phase 01 using this corpus knowledge
            )
            
            # Export questions for user review
            questions_path = output_dir / "clarification_questions.json"
            engagement.export_questions(str(questions_path))
        
        # Save checkpoint
        state_manager.save_checkpoint("engagement", engagement)
        state_manager.save_checkpoint("corpus_knowledge", engagement.corpus_knowledge)
        
        # Update metrics
        engagement_stats = engagement.get_statistics()
        metrics.clarification_questions_asked = engagement_stats['total_questions']
        metrics.user_responses_received = engagement_stats['questions_answered']
        metrics.end_phase("02_interactive_engagement")
        
        # Save metrics
        metrics_path = output_dir / "02_interactive_engagement_metrics.txt"
        with open(metrics_path, 'w', encoding='utf-8') as f:
            f.write(metrics.generate_report())
        
        # Mark phase complete
        phase_data = {
            'questions_generated': engagement_stats['total_questions'],
            'questions_answered': engagement_stats['questions_answered'],
            'critical_questions': engagement_stats['critical_questions'],
            'understanding_confidence': engagement_stats['understanding_confidence'],
            'corpus_purpose': engagement.corpus_knowledge.corpus_purpose,
            'domain': engagement.corpus_knowledge.domain
        }
        
        state_manager.mark_phase_completed("01_interactive_engagement", phase_data)
        
        print(f"\n{'='*80}")
        print("PHASE 01 COMPLETE")
        print(f"{'='*80}")
        print(f"Questions generated: {engagement_stats['total_questions']}")
        print(f"Questions answered: {engagement_stats['questions_answered']}")
        print(f"Understanding confidence: {engagement_stats['understanding_confidence']:.2f}")
        
        if not clarifications_file and engagement.questions:
            print(f"\nClarification questions exported to: {output_dir / 'clarification_questions.json'}")
            print("\n⚠ RECOMMENDED: Answer clarification questions before proceeding")
            print("To provide answers:")
            print(f"  1. Edit {output_dir / 'clarification_questions.json'}")
            print(f"  2. Fill in the 'answer' fields in 'unanswered_questions'")
            print(f"  3. Rerun: --phase phase_01_interactive_engagement --clarifications clarification_questions.json")
            print(f"\nOr skip and proceed to: 02_schema_discovery (schema will be less optimized)")
        
        print(f"\nNext phase: 02_schema_discovery.py (will use corpus knowledge from this phase)")
        print(f"{'='*80}\n")
    
    except Exception as e:
        logger.error(f"Interactive engagement phase failed: {e}", exc_info=True)
        metrics.end_phase("01_interactive_engagement")
        raise


async def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(description="Phase 02: Interactive Engagement")
    parser.add_argument(
        "--output-directory",
        required=True,
        help="Path to output directory"
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Disable interactive mode (just generate questions)"
    )
    parser.add_argument(
        "--clarifications",
        help="Path to clarifications file with user answers"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force rerun even if phase already completed"
    )
    
    args = parser.parse_args()
    
    await run_interactive_engagement(
        output_directory=args.output_directory,
        interactive_mode=not args.non_interactive,
        clarifications_file=args.clarifications,
        force_rerun=args.force
    )


if __name__ == "__main__":
    asyncio.run(main())

