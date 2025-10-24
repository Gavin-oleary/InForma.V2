"""
User Prompts & Gatekeeping
Interactive prompts for optional pipeline phases
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class UserPrompts:
    """Manages user prompts for optional pipeline phases"""
    
    @staticmethod
    def prompt_interactive_session(non_interactive: bool = False) -> bool:
        """
        Prompt user about running interactive corpus understanding session.
        
        Args:
            non_interactive: If True, auto-skip prompt
            
        Returns:
            True if user wants to run interactive session, False to skip
        """
        if non_interactive:
            logger.info("Non-interactive mode: Skipping interactive session")
            return False
        
        print("\n" + "="*80)
        print("🤖 INTERACTIVE CORPUS UNDERSTANDING SESSION")
        print("="*80)
        print("\nThis optional session helps the pipeline understand:")
        print("  • The PURPOSE of your document collection")
        print("  • The DOMAIN and industry context")
        print("  • ORGANIZATIONAL structure (departments, locations)")
        print("  • PRIMARY document types and their uses")
        print("\nBenefits:")
        print("  ✓ Improves metadata extraction accuracy")
        print("  ✓ Better schema discovery")
        print("  ✓ More relevant entity recognition")
        print("  ✓ Enhanced knowledge graph quality")
        print("\nTime Required: 5-10 minutes (3-5 questions per iteration)")
        print("\nYou can:")
        print("  • Answer questions now and proceed")
        print("  • Skip and use default heuristics")
        print("  • Exit and resume later with clarifications file")
        print("="*80)
        
        while True:
            choice = input("\nRun interactive session? [y/n/e(xit)]: ").strip().lower()
            
            if choice == 'y':
                logger.info("User chose to run interactive session")
                return True
            elif choice == 'n':
                print("\n⚠️  Skipping interactive session.")
                print("   Pipeline will use heuristics for corpus understanding.")
                logger.info("User chose to skip interactive session")
                return False
            elif choice == 'e':
                print("\n👋 Exiting pipeline.")
                print("   Resume later with: python scripts/run_pipeline.py")
                logger.info("User chose to exit pipeline")
                exit(0)
            else:
                print("Invalid choice. Please enter 'y', 'n', or 'e'.")
    
    @staticmethod
    def prompt_conflict_detection(non_interactive: bool = False, 
                                  documents_count: int = 0) -> bool:
        """
        Prompt user about running conflict detection phase.
        
        Args:
            non_interactive: If True, auto-skip prompt
            documents_count: Number of documents in corpus
            
        Returns:
            True if user wants to run conflict detection, False to skip
        """
        if non_interactive:
            logger.info("Non-interactive mode: Skipping conflict detection")
            return False
        
        # Estimate time based on document count
        estimated_time = UserPrompts._estimate_conflict_time(documents_count)
        
        print("\n" + "="*80)
        print("🔍 CONFLICT DETECTION (Optional)")
        print("="*80)
        print("\nThis phase analyzes documents for:")
        print("  • Contradictory requirements")
        print("  • Data inconsistencies (conflicting values)")
        print("  • Broken cross-references")
        print("  • Version mismatches")
        print("\nConfiguration:")
        print(f"  • Documents to analyze: {documents_count:,}")
        print(f"  • Estimated time: {estimated_time}")
        print("  • Uses: Rule-based + LLM validation")
        print("\n💡 TIP: Recommended if:")
        print("  ✓ Documents have version control")
        print("  ✓ Multiple departments/sources")
        print("  ✓ Regulatory compliance requirements")
        print("  ✓ Large corpus with potential overlaps")
        print("\n⚠️  Skip if:")
        print("  ✗ Single-source, authoritative documents")
        print("  ✗ Time-sensitive analysis needed")
        print("  ✗ Documents are already validated")
        print("="*80)
        
        while True:
            choice = input("\nRun conflict detection? [y/n]: ").strip().lower()
            
            if choice == 'y':
                logger.info("User chose to run conflict detection")
                return True
            elif choice == 'n':
                print("\n⚠️  Skipping conflict detection.")
                print("   Proceeding to pipeline completion.")
                logger.info("User chose to skip conflict detection")
                return False
            else:
                print("Invalid choice. Please enter 'y' or 'n'.")
    
    @staticmethod
    def _estimate_conflict_time(doc_count: int) -> str:
        """
        Estimate conflict detection time.
        
        Args:
            doc_count: Number of documents
            
        Returns:
            Time estimate string
        """
        if doc_count < 100:
            return "~2-5 minutes"
        elif doc_count < 500:
            return "~5-15 minutes"
        elif doc_count < 1000:
            return "~15-30 minutes"
        else:
            return "~30-60 minutes (large corpus)"
    
    @staticmethod
    def prompt_threshold_not_met(objective_score: float, 
                                 quality_score: float,
                                 suggestions: list) -> str:
        """
        Prompt when interactive session threshold not met.
        
        Args:
            objective_score: Current objective score
            quality_score: Current quality score
            suggestions: List of improvement suggestions
            
        Returns:
            User choice: 'continue', 'skip', or 'exit'
        """
        threshold = 0.85
        gap = threshold - objective_score
        
        print("\n" + "="*80)
        print("⚠️  THRESHOLD CHECK")
        print("="*80)
        print(f"\n  Objective Score: {objective_score:.1%} (Threshold: {threshold:.0%})")
        print(f"  Quality Score:   {quality_score:.1%}")
        print(f"  Gap Remaining:   {gap:.1%}")
        print("\n💡 Suggestions to improve score:")
        for i, suggestion in enumerate(suggestions, 1):
            print(f"   {i}. {suggestion}")
        print("\nOptions:")
        print("  [c] Continue with more questions (recommended)")
        print("  [s] Skip to next phase (may reduce accuracy)")
        print("  [e] Exit and resume later")
        print("="*80)
        
        while True:
            choice = input("\nYour choice [c/s/e]: ").strip().lower()
            
            if choice in ['c', 's', 'e']:
                if choice == 'c':
                    logger.info("User chose to continue interactive session")
                    return 'continue'
                elif choice == 's':
                    logger.info("User chose to skip to next phase")
                    return 'skip'
                else:
                    logger.info("User chose to exit")
                    return 'exit'
            else:
                print("Invalid choice. Please enter 'c', 's', or 'e'.")
    
    @staticmethod
    def prompt_threshold_met(objective_score: float, 
                            quality_score: float) -> str:
        """
        Prompt when interactive session threshold is met.
        
        Args:
            objective_score: Current objective score
            quality_score: Current quality score
            
        Returns:
            User choice: 'continue' or 'proceed'
        """
        print("\n" + "="*80)
        print("✅ THRESHOLD REACHED!")
        print("="*80)
        print(f"\n  Objective Score: {objective_score:.1%} ✓")
        print(f"  Quality Score:   {quality_score:.1%}")
        print("\nOptions:")
        print("  [p] Proceed to next phase (recommended)")
        print("  [c] Continue for higher quality")
        print("="*80)
        
        while True:
            choice = input("\nYour choice [p/c]: ").strip().lower()
            
            if choice in ['p', 'c']:
                if choice == 'p':
                    logger.info("User chose to proceed to next phase")
                    return 'proceed'
                else:
                    logger.info("User chose to continue for higher quality")
                    return 'continue'
            else:
                print("Invalid choice. Please enter 'p' or 'c'.")
    
    @staticmethod
    def display_pipeline_header(phase_name: str, phase_number: str):
        """
        Display standardized phase header.
        
        Args:
            phase_name: Human-readable phase name
            phase_number: Phase number (e.g., "01")
        """
        print("\n" + "="*80)
        print(f"PHASE {phase_number}: {phase_name.upper()}")
        print("="*80 + "\n")
    
    @staticmethod
    def display_pipeline_footer(phase_name: str, next_phase: Optional[str] = None):
        """
        Display standardized phase footer.
        
        Args:
            phase_name: Human-readable phase name
            next_phase: Next phase to run (optional)
        """
        print("\n" + "="*80)
        print(f"PHASE COMPLETE: {phase_name.upper()}")
        print("="*80)
        
        if next_phase:
            print(f"Next: {next_phase}")
        else:
            print("ALL PIPELINE PHASES COMPLETE! 🎉")
        
        print("="*80 + "\n")
    
    @staticmethod
    def warn_invalidation(phase_name: str, affected_phases: list, non_interactive: bool = False) -> str:
        """
        Warn user about checkpoint invalidation.
        
        Args:
            phase_name: Phase that will be rerun
            affected_phases: List of phases that will be invalidated
            non_interactive: If True, auto-proceed with invalidation
            
        Returns:
            User choice: 'proceed', 'cancel'
        """
        if non_interactive:
            logger.info(f"Non-interactive mode: Auto-invalidating {len(affected_phases)} downstream phases")
            return 'proceed'
        
        print("\n" + "="*80)
        print("⚠️  CHECKPOINT INVALIDATION WARNING")
        print("="*80)
        print(f"\nRerunning phase: {UserPrompts._format_phase_name(phase_name)}")
        print(f"\nThis will invalidate {len(affected_phases)} downstream checkpoint(s):")
        print()
        
        for i, affected in enumerate(affected_phases, 1):
            print(f"  {i}. {UserPrompts._format_phase_name(affected)}")
        
        print("\n💡 Why invalidation happens:")
        print("   Downstream phases depend on outputs from this phase.")
        print("   When you rerun this phase, those outputs change,")
        print("   making downstream checkpoints stale and invalid.")
        print("\n🔄 What will happen:")
        print("   • Affected checkpoints will be deleted")
        print("   • Those phases will need to be rerun")
        print("   • Your data will remain consistent")
        print("\nOptions:")
        print("  [p] Proceed with invalidation (recommended)")
        print("  [c] Cancel and exit")
        print("="*80)
        
        while True:
            choice = input("\nYour choice [p/c]: ").strip().lower()
            
            if choice in ['p', 'c']:
                if choice == 'p':
                    logger.info(f"User approved invalidation of {len(affected_phases)} phases")
                    return 'proceed'
                else:
                    logger.info("User cancelled phase rerun to avoid invalidation")
                    return 'cancel'
            else:
                print("Invalid choice. Please enter 'p' or 'c'.")
    
    @staticmethod
    def display_invalidation_summary(invalidated_phases: list):
        """
        Display summary after invalidation.
        
        Args:
            invalidated_phases: List of phases that were invalidated
        """
        if not invalidated_phases:
            return
        
        print("\n" + "="*80)
        print(f"✓ Invalidated {len(invalidated_phases)} checkpoint(s)")
        print("="*80)
        
        for phase in invalidated_phases:
            print(f"  • {UserPrompts._format_phase_name(phase)}")
        
        print("\n💡 These phases will be rerun automatically if you continue the pipeline.")
        print("="*80 + "\n")
    
    @staticmethod
    def _format_phase_name(phase_id: str) -> str:
        """
        Format phase ID to human-readable name.
        
        Args:
            phase_id: Phase ID like "03_baseline_extraction"
            
        Returns:
            Formatted name like "Phase 03: Baseline Extraction"
        """
        if not phase_id:
            return ""
        
        parts = phase_id.split('_', 1)
        if len(parts) == 2:
            num, name = parts
            name_formatted = ' '.join(word.capitalize() for word in name.split('_'))
            return f"Phase {num}: {name_formatted}"
        else:
            return phase_id.replace('_', ' ').title()

