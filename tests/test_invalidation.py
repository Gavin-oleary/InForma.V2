"""
Test suite for checkpoint invalidation logic
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import tempfile
import shutil

from src.utils.state_manager import PipelineStateManager, PipelineState


class TestInvalidationDetection:
    """Test invalidation detection and downstream phase tracking"""
    
    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for tests"""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path)
    
    @pytest.fixture
    def state_manager(self, temp_dir):
        """Create state manager with test state"""
        manager = PipelineStateManager(temp_dir)
        manager.state = PipelineState(
            source_directory=str(temp_dir / "source"),
            output_directory=str(temp_dir / "output")
        )
        # Mark some phases as completed
        manager.state.phases_completed = [
            "00_preprocessing",
            "01_interactive_engagement",
            "02_schema_discovery",
            "03_baseline_extraction",
            "04_llm_enrichment"
        ]
        return manager
    
    def test_dependency_graph_exists(self):
        """Test that dependency graph is properly defined"""
        assert hasattr(PipelineStateManager, 'PHASE_DEPENDENCIES')
        assert isinstance(PipelineStateManager.PHASE_DEPENDENCIES, dict)
        assert "00_preprocessing" in PipelineStateManager.PHASE_DEPENDENCIES
        assert len(PipelineStateManager.PHASE_DEPENDENCIES) == 10  # All 10 phases
    
    def test_get_downstream_phases_preprocessing(self, state_manager):
        """Test getting downstream phases for phase 00"""
        downstream = state_manager.get_downstream_phases("00_preprocessing")
        
        # All phases except 00 depend on preprocessing (directly or indirectly)
        assert "01_interactive_engagement" in downstream
        assert "02_schema_discovery" in downstream
        assert "03_baseline_extraction" in downstream
        assert "00_preprocessing" not in downstream  # Not self
    
    def test_get_downstream_phases_baseline(self, state_manager):
        """Test getting downstream phases for baseline extraction"""
        downstream = state_manager.get_downstream_phases("03_baseline_extraction")
        
        # Only LLM enrichment and its downstream phases
        assert "04_llm_enrichment" in downstream
        assert "05_artifact_creation" in downstream
        assert "06_vector_population" in downstream
        assert "07_knowledge_graph" in downstream
        assert "08_generate_reports" in downstream
        assert "09_conflict_detection" in downstream
        
        # Not upstream phases
        assert "00_preprocessing" not in downstream
        assert "01_interactive_engagement" not in downstream
        assert "02_schema_discovery" not in downstream
    
    def test_get_downstream_phases_leaf_node(self, state_manager):
        """Test downstream phases for a leaf node (no dependents)"""
        downstream = state_manager.get_downstream_phases("09_conflict_detection")
        
        # Conflict detection is a leaf - no downstream phases
        assert len(downstream) == 0
    
    def test_check_invalidation_no_completed_downstream(self, state_manager):
        """Test check_invalidation when no downstream phases are completed"""
        # Clear completed phases
        state_manager.state.phases_completed = ["00_preprocessing", "01_interactive_engagement"]
        
        result = state_manager.check_invalidation("00_preprocessing")
        
        assert result['will_invalidate'] is True  # Has downstream
        assert "02_schema_discovery" in result['affected_phases']
        assert len(result['completed_affected']) == 1  # Only 01 is completed downstream
    
    def test_check_invalidation_with_completed_downstream(self, state_manager):
        """Test check_invalidation when downstream phases are completed"""
        result = state_manager.check_invalidation("03_baseline_extraction")
        
        assert result['will_invalidate'] is True
        assert "04_llm_enrichment" in result['completed_affected']
        assert len(result['completed_affected']) == 1  # Only phase 04 directly completed
    
    def test_check_invalidation_no_state(self, temp_dir):
        """Test check_invalidation without loaded state"""
        manager = PipelineStateManager(temp_dir)
        # Don't initialize state
        
        result = manager.check_invalidation("00_preprocessing")
        
        assert result['will_invalidate'] is False
        assert len(result['affected_phases']) == 0
        assert len(result['completed_affected']) == 0
    
    def test_invalidate_phase(self, state_manager):
        """Test invalidating a single phase"""
        # Create a checkpoint file
        checkpoint_path = state_manager.get_checkpoint_path("03")
        checkpoint_path.parent.mkdir(exist_ok=True, parents=True)
        checkpoint_path.write_text("test checkpoint")
        
        # Ensure phase is in completed list and has data
        if "03_baseline_extraction" not in state_manager.state.phases_completed:
            state_manager.state.phases_completed.append("03_baseline_extraction")
        state_manager.state.phase_data["03_baseline_extraction"] = {"test": "data"}
        
        # Verify it's there before invalidation
        assert "03_baseline_extraction" in state_manager.state.phases_completed
        assert "03_baseline_extraction" in state_manager.state.phase_data
        
        # Invalidate
        state_manager.invalidate_phase("03_baseline_extraction")
        
        # Verify removal
        assert "03_baseline_extraction" not in state_manager.state.phases_completed
        assert "03_baseline_extraction" not in state_manager.state.phase_data
        assert not checkpoint_path.exists()
    
    def test_invalidate_downstream(self, state_manager):
        """Test invalidating all downstream phases"""
        invalidated = state_manager.invalidate_downstream("03_baseline_extraction")
        
        # Should invalidate phase 04 (and it would cascade if 05, 06, etc. were completed)
        assert "04_llm_enrichment" in invalidated
        assert "04_llm_enrichment" not in state_manager.state.phases_completed
    
    def test_recursive_downstream_detection(self, state_manager):
        """Test that downstream detection works recursively"""
        # If we rerun phase 00, it should invalidate everything downstream
        downstream = state_manager.get_downstream_phases("00_preprocessing")
        
        # Should include all phases except 00 itself
        expected_phases = [
            "01_interactive_engagement",
            "02_schema_discovery",
            "03_baseline_extraction",
            "04_llm_enrichment",
            "05_artifact_creation",
            "06_vector_population",
            "07_knowledge_graph",
            "08_generate_reports",
            "09_conflict_detection"
        ]
        
        for phase in expected_phases:
            assert phase in downstream


class TestInvalidationWarnings:
    """Test invalidation warning display"""
    
    @patch('builtins.input', return_value='p')
    def test_warn_invalidation_proceed(self, mock_input):
        """Test user proceeding with invalidation"""
        from src.utils.user_prompts import UserPrompts
        
        result = UserPrompts.warn_invalidation(
            phase_name="03_baseline_extraction",
            affected_phases=["04_llm_enrichment", "05_artifact_creation"],
            non_interactive=False
        )
        
        assert result == 'proceed'
    
    @patch('builtins.input', return_value='c')
    def test_warn_invalidation_cancel(self, mock_input):
        """Test user cancelling invalidation"""
        from src.utils.user_prompts import UserPrompts
        
        result = UserPrompts.warn_invalidation(
            phase_name="03_baseline_extraction",
            affected_phases=["04_llm_enrichment"],
            non_interactive=False
        )
        
        assert result == 'cancel'
    
    def test_warn_invalidation_non_interactive(self):
        """Test invalidation in non-interactive mode"""
        from src.utils.user_prompts import UserPrompts
        
        result = UserPrompts.warn_invalidation(
            phase_name="03_baseline_extraction",
            affected_phases=["04_llm_enrichment"],
            non_interactive=True
        )
        
        assert result == 'proceed'
    
    def test_display_invalidation_summary(self, capsys):
        """Test invalidation summary display"""
        from src.utils.user_prompts import UserPrompts
        
        UserPrompts.display_invalidation_summary([
            "04_llm_enrichment",
            "05_artifact_creation"
        ])
        
        captured = capsys.readouterr()
        assert "Invalidated 2 checkpoint(s)" in captured.out
        assert "Phase 04" in captured.out
        assert "Phase 05" in captured.out
    
    def test_format_phase_name(self):
        """Test phase name formatting"""
        from src.utils.user_prompts import UserPrompts
        
        formatted = UserPrompts._format_phase_name("03_baseline_extraction")
        assert formatted == "Phase 03: Baseline Extraction"
        
        formatted = UserPrompts._format_phase_name("09_conflict_detection")
        assert formatted == "Phase 09: Conflict Detection"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

