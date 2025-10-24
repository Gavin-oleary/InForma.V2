"""
Test suite for progress manager with rich progress bars
"""

import pytest
from unittest.mock import patch, MagicMock
from src.utils.progress_manager import PipelineProgressManager, get_progress_manager, reset_progress_manager


class TestProgressManager:
    """Test progress manager functionality"""
    
    def test_init_progress_manager(self):
        """Test progress manager initialization"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=False)
        
        assert manager.total_phases == 10
        assert manager.current_phase_num == 0
        assert manager.completed_phases == 0
        assert manager.skipped_phases == 0
        assert manager.failed_phases == 0
    
    def test_init_non_interactive_mode(self):
        """Test non-interactive mode initialization"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        
        assert manager.non_interactive is True
        assert manager.console is not None
    
    def test_start_pipeline_non_interactive(self):
        """Test starting pipeline in non-interactive mode"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        
        # Should not raise exception
        manager.start_pipeline("/test/path")
        
        assert manager.pipeline_start_time is not None
    
    def test_start_phase(self):
        """Test starting a phase"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        
        manager.start_phase(1, "Test Phase", total_items=100)
        
        assert manager.current_phase_num == 1
        assert manager.current_phase_name == "Test Phase"
        assert manager.phase_start_time is not None
    
    def test_update_phase_non_interactive(self):
        """Test updating phase progress in non-interactive mode"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        manager.start_phase(1, "Test Phase", total_items=100)
        
        # Should not raise exception
        manager.update_phase(advance=10, message="Processing...")
    
    def test_complete_phase_success(self):
        """Test completing phase successfully"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        manager.start_phase(1, "Test Phase")
        
        manager.complete_phase(success=True)
        
        assert manager.completed_phases == 1
        assert manager.failed_phases == 0
    
    def test_complete_phase_failure(self):
        """Test completing phase with failure"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        manager.start_phase(1, "Test Phase")
        
        manager.complete_phase(success=False)
        
        assert manager.completed_phases == 0
        assert manager.failed_phases == 1
    
    def test_skip_phase(self):
        """Test skipping a phase"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        
        manager.skip_phase(2, "Optional Phase", reason="user declined")
        
        assert manager.skipped_phases == 1
    
    def test_complete_pipeline_success(self):
        """Test completing pipeline successfully"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        manager.start_pipeline("/test/path")
        
        # Complete a few phases
        for i in range(3):
            manager.start_phase(i, f"Phase {i}")
            manager.complete_phase(success=True)
        
        manager.complete_pipeline(success=True)
        
        assert manager.completed_phases == 3
    
    def test_complete_pipeline_failure(self):
        """Test completing pipeline with failure"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        manager.start_pipeline("/test/path")
        
        # Complete with failure
        manager.start_phase(0, "Phase 0")
        manager.complete_phase(success=False)
        
        manager.complete_pipeline(success=False)
        
        assert manager.failed_phases == 1
    
    def test_display_phase_summary(self):
        """Test displaying phase summary"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        
        stats = {
            'documents_processed': 100,
            'entities_extracted': 1500,
            'processing_time': 45.2
        }
        
        # Should not raise exception
        manager.display_phase_summary("Test Phase", stats)
    
    def test_print_message(self):
        """Test printing message"""
        manager = PipelineProgressManager(total_phases=10, non_interactive=True)
        
        # Should not raise exception
        manager.print_message("Test message", style="bold")
    
    def test_singleton_pattern(self):
        """Test progress manager singleton pattern"""
        # Reset singleton
        reset_progress_manager()
        
        manager1 = get_progress_manager(total_phases=10, non_interactive=False)
        manager2 = get_progress_manager(total_phases=10, non_interactive=False)
        
        assert manager1 is manager2
        
        # Reset for other tests
        reset_progress_manager()
    
    def test_reset_progress_manager(self):
        """Test resetting progress manager singleton"""
        manager1 = get_progress_manager(total_phases=10, non_interactive=False)
        
        reset_progress_manager()
        
        manager2 = get_progress_manager(total_phases=10, non_interactive=False)
        
        assert manager1 is not manager2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

