"""
Pipeline State Management
Handles checkpointing and state persistence between pipeline phases
"""

from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime
import json
import pickle
import logging

logger = logging.getLogger(__name__)


@dataclass
class PipelineState:
    """Tracks pipeline execution state and progress"""
    
    # Configuration
    source_directory: str
    output_directory: str
    
    # Phase completion tracking
    phases_completed: List[str] = field(default_factory=list)
    current_phase: Optional[str] = None
    
    # Document tracking
    total_documents: int = 0
    documents_processed: int = 0
    documents_failed: int = 0
    
    # Artifact paths
    artifacts: Dict[str, str] = field(default_factory=dict)
    
    # Metadata
    started_at: str = field(default_factory=lambda: datetime.now().isoformat())
    last_updated: str = field(default_factory=lambda: datetime.now().isoformat())
    
    # Phase-specific data
    phase_data: Dict[str, Any] = field(default_factory=dict)


class PipelineStateManager:
    """
    Manages pipeline state persistence
    Allows resuming from checkpoints
    Handles checkpoint invalidation when upstream phases change
    """
    
    # Phase dependency graph (downstream depends on upstream)
    PHASE_DEPENDENCIES = {
        "00_preprocessing": [],
        "01_interactive_engagement": ["00_preprocessing"],
        "02_schema_discovery": ["00_preprocessing", "01_interactive_engagement"],  # Schema can use interactive results
        "03_baseline_extraction": ["00_preprocessing", "02_schema_discovery"],
        "04_llm_enrichment": ["00_preprocessing", "03_baseline_extraction"],
        "05_artifact_creation": ["04_llm_enrichment"],
        "06_vector_population": ["05_artifact_creation"],  # Depends on artifact creation
        "07_knowledge_graph": ["04_llm_enrichment"],
        "08_generate_reports": ["04_llm_enrichment"],
        "09_conflict_detection": ["04_llm_enrichment"]
    }
    
    def __init__(self, output_dir: Path):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)
        
        self.state_file = self.output_dir / "pipeline_state.json"
        self.checkpoint_dir = self.output_dir / "checkpoints"
        self.checkpoint_dir.mkdir(exist_ok=True)
        
        self.state: Optional[PipelineState] = None
    
    def initialize_state(self, source_directory: str) -> PipelineState:
        """Initialize new pipeline state"""
        
        self.state = PipelineState(
            source_directory=source_directory,
            output_directory=str(self.output_dir)
        )
        
        self.save_state()
        logger.info(f"Initialized new pipeline state")
        return self.state
    
    def load_state(self) -> Optional[PipelineState]:
        """Load existing pipeline state"""
        
        if not self.state_file.exists():
            return None
        
        try:
            with open(self.state_file, 'r', encoding='utf-8') as f:
                state_dict = json.load(f)
            
            self.state = PipelineState(**state_dict)
            logger.info(f"Loaded pipeline state: {len(self.state.phases_completed)} phases completed")
            
            # Check for legacy checkpoints
            if self.detect_legacy_checkpoints():
                print(f"\n{'='*80}")
                print("⚠️  LEGACY CHECKPOINTS DETECTED")
                print(f"{'='*80}")
                print("This version uses new phase numbering:")
                print("  • Phase 01: Interactive Engagement (was Phase 02)")
                print("  • Phase 02: Schema Discovery (was Phase 01)")
                print("  • Phase 07: Knowledge Graph (was Phase 08)")
                print("  • Phase 08: Generate Reports (was Phase 09)")
                print("  • Phase 09: Conflict Detection (was Phase 07)")
                print("\nLegacy checkpoints may not be compatible.")
                print("Recommendation: Start fresh with --force")
                print(f"{'='*80}\n")
                
                response = input("Continue with old checkpoints? [y/N]: ").strip().lower()
                if response != 'y':
                    import sys
                    print("\nExiting. Use --force to start fresh.")
                    sys.exit(0)
            
            return self.state
        
        except Exception as e:
            logger.error(f"Failed to load pipeline state: {e}")
            return None
    
    def save_state(self):
        """Save current pipeline state"""
        
        if not self.state:
            return
        
        self.state.last_updated = datetime.now().isoformat()
        
        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(self.state), f, indent=2, ensure_ascii=False)
        
        logger.debug("Pipeline state saved")
    
    def mark_phase_started(self, phase_name: str):
        """Mark a phase as started"""
        
        if not self.state:
            raise RuntimeError("State not initialized")
        
        self.state.current_phase = phase_name
        self.save_state()
        
        logger.info(f"Phase started: {phase_name}")
    
    def mark_phase_completed(self, phase_name: str, phase_data: Dict = None):
        """Mark a phase as completed"""
        
        if not self.state:
            raise RuntimeError("State not initialized")
        
        if phase_name not in self.state.phases_completed:
            self.state.phases_completed.append(phase_name)
        
        if phase_data:
            self.state.phase_data[phase_name] = phase_data
        
        self.state.current_phase = None
        self.save_state()
        
        logger.info(f"Phase completed: {phase_name}")
    
    def is_phase_completed(self, phase_name: str) -> bool:
        """Check if phase has been completed"""
        
        if not self.state:
            return False
        
        return phase_name in self.state.phases_completed
    
    def get_phase_data(self, phase_name: str) -> Optional[Dict]:
        """Get data saved by a completed phase"""
        
        if not self.state:
            return None
        
        return self.state.phase_data.get(phase_name)
    
    def get_checkpoint_path(self, phase_num: str) -> Path:
        """
        Get checkpoint path for a phase
        Phase-numbered checkpoints: 00_completed_checkpoint, 01_completed_checkpoint, etc.
        Example: reports/checkpoints/00_completed_checkpoint.pkl
        Example: reports/checkpoints/01_completed_checkpoint.pkl
        """
        return self.checkpoint_dir / f"{phase_num}_completed_checkpoint.pkl"
    
    def detect_legacy_checkpoints(self) -> bool:
        """
        Detect if old checkpoint format exists
        Legacy names: documents, engagement, schema, documents_enriched, etc.
        """
        legacy_names = [
            'documents', 'engagement', 'schema', 'documents_enriched',
            'documents_with_baseline', 'corpus_knowledge', 'schema_discovery',
            'artifact_manager', 'confidence_calculator'
        ]
        
        for name in legacy_names:
            if (self.checkpoint_dir / f"{name}.pkl").exists():
                return True
        
        return False
    
    def save_checkpoint(self, checkpoint_name: str, data: Any):
        """Save a checkpoint file"""
        
        checkpoint_path = self.checkpoint_dir / f"{checkpoint_name}.pkl"
        
        with open(checkpoint_path, 'wb') as f:
            pickle.dump(data, f)
        
        # Also save artifact path in state
        if self.state:
            self.state.artifacts[checkpoint_name] = str(checkpoint_path)
            self.save_state()
        
        logger.info(f"Checkpoint saved: {checkpoint_name}")
    
    def load_checkpoint(self, checkpoint_name: str) -> Optional[Any]:
        """Load a checkpoint file"""
        
        checkpoint_path = self.checkpoint_dir / f"{checkpoint_name}.pkl"
        
        if not checkpoint_path.exists():
            logger.warning(f"Checkpoint not found: {checkpoint_name}")
            return None
        
        try:
            with open(checkpoint_path, 'rb') as f:
                data = pickle.load(f)
            
            logger.info(f"Checkpoint loaded: {checkpoint_name}")
            return data
        
        except Exception as e:
            logger.error(f"Failed to load checkpoint {checkpoint_name}: {e}")
            return None
    
    def invalidate_phase(self, phase_name: str):
        """
        Mark phase as incomplete and delete its checkpoint
        Used when upstream phases are re-run, invalidating downstream results
        """
        if not self.state:
            return
        
        # Remove from completed phases
        if phase_name in self.state.phases_completed:
            self.state.phases_completed.remove(phase_name)
            logger.info(f"Phase invalidated: {phase_name}")
        
        # Remove phase data
        if phase_name in self.state.phase_data:
            del self.state.phase_data[phase_name]
        
        # Delete checkpoint file (try both old and new naming)
        phase_num = phase_name.split('_')[0] if '_' in phase_name else phase_name
        checkpoint_path = self.get_checkpoint_path(phase_num)
        if checkpoint_path.exists():
            checkpoint_path.unlink()
            logger.info(f"Deleted checkpoint: {checkpoint_path.name}")
        
        self.save_state()
    
    def get_downstream_phases(self, phase_name: str) -> List[str]:
        """
        Get all phases that depend on the given phase (directly or indirectly).
        
        Args:
            phase_name: Phase to check
            
        Returns:
            List of downstream phase names
        """
        downstream = set()
        
        # Find all phases that depend on this one
        for phase, dependencies in self.PHASE_DEPENDENCIES.items():
            if phase_name in dependencies:
                downstream.add(phase)
                # Recursively find downstream phases
                downstream.update(self.get_downstream_phases(phase))
        
        return sorted(list(downstream))
    
    def check_invalidation(self, phase_name: str) -> Dict[str, Any]:
        """
        Check if rerunning a phase will invalidate downstream checkpoints.
        
        Args:
            phase_name: Phase that will be rerun
            
        Returns:
            Dictionary with:
                - will_invalidate: bool
                - affected_phases: List[str] of phases that will be invalidated
                - completed_affected: List[str] of affected phases that have checkpoints
        """
        if not self.state:
            return {
                'will_invalidate': False,
                'affected_phases': [],
                'completed_affected': []
            }
        
        # Get all downstream phases
        downstream = self.get_downstream_phases(phase_name)
        
        # Filter to only completed phases
        completed_downstream = [
            p for p in downstream 
            if p in self.state.phases_completed
        ]
        
        return {
            'will_invalidate': len(completed_downstream) > 0,
            'affected_phases': downstream,
            'completed_affected': completed_downstream
        }
    
    def invalidate_downstream(self, phase_name: str) -> List[str]:
        """
        Invalidate all downstream phases when a phase is rerun.
        
        Args:
            phase_name: Phase that was rerun
            
        Returns:
            List of invalidated phase names
        """
        invalidation_info = self.check_invalidation(phase_name)
        invalidated = []
        
        for downstream_phase in invalidation_info['completed_affected']:
            self.invalidate_phase(downstream_phase)
            invalidated.append(downstream_phase)
        
        if invalidated:
            logger.info(f"Invalidated {len(invalidated)} downstream phases due to {phase_name} rerun")
        
        return invalidated
    
    def reset_pipeline(self, keep_artifacts: bool = False):
        """Reset pipeline state (for re-running from scratch)"""
        
        if self.state:
            source_dir = self.state.source_directory
            
            if keep_artifacts:
                artifacts = self.state.artifacts
                self.state = PipelineState(
                    source_directory=source_dir,
                    output_directory=str(self.output_dir),
                    artifacts=artifacts
                )
            else:
                self.state = PipelineState(
                    source_directory=source_dir,
                    output_directory=str(self.output_dir)
                )
            
            self.save_state()
            logger.info("Pipeline state reset")
    
    def get_resumable_phases(self) -> List[str]:
        """Get list of phases that can be resumed/rerun"""
        
        all_phases = [
            "00_preprocessing",
            "01_interactive_engagement",     # SWAPPED: Was 02
            "02_schema_discovery",           # SWAPPED: Was 01
            "03_baseline_extraction",
            "04_llm_enrichment",
            "05_artifact_creation",
            "06_vector_population",          # NEW: Populates PGPT VDB
            "07_knowledge_graph",            # RENAMED: Was 08
            "08_generate_reports",           # RENAMED: Was 09
            "09_conflict_detection"          # RENAMED: Was 07
        ]
        
        if not self.state:
            return all_phases
        
        # Return phases not yet completed
        return [p for p in all_phases if p not in self.state.phases_completed]
    
    def print_status(self):
        """Print current pipeline status"""
        
        if not self.state:
            print("No pipeline state found")
            return
        
        print(f"\n{'='*80}")
        print("PIPELINE STATUS")
        print(f"{'='*80}")
        print(f"Source Directory: {self.state.source_directory}")
        print(f"Output Directory: {self.state.output_directory}")
        print(f"Started: {self.state.started_at}")
        print(f"Last Updated: {self.state.last_updated}")
        print(f"\nDocuments:")
        print(f"  Total: {self.state.total_documents}")
        print(f"  Processed: {self.state.documents_processed}")
        print(f"  Failed: {self.state.documents_failed}")
        print(f"\nPhases Completed: {len(self.state.phases_completed)}/10")
        for phase in self.state.phases_completed:
            print(f"  ✓ {phase}")
        
        resumable = self.get_resumable_phases()
        if resumable:
            print(f"\nNext Phases ({len(resumable)}):")
            for phase in resumable[:5]:
                print(f"  ○ {phase}")
        
        if self.state.artifacts:
            print(f"\nArtifacts Generated: {len(self.state.artifacts)}")
            for name in list(self.state.artifacts.keys())[:5]:
                print(f"  • {name}")
        
        print(f"{'='*80}\n")

