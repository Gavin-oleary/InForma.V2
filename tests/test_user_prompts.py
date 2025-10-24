"""
Test suite for user prompts and gatekeeping logic
"""

import pytest
from unittest.mock import patch, MagicMock
from src.utils.user_prompts import UserPrompts


class TestUserPrompts:
    """Test user prompts functionality"""
    
    def test_prompt_interactive_session_non_interactive_mode(self):
        """Test that non-interactive mode auto-skips prompts"""
        result = UserPrompts.prompt_interactive_session(non_interactive=True)
        assert result is False
    
    @patch('builtins.input', return_value='y')
    def test_prompt_interactive_session_user_accepts(self, mock_input):
        """Test user accepting interactive session"""
        result = UserPrompts.prompt_interactive_session(non_interactive=False)
        assert result is True
    
    @patch('builtins.input', return_value='n')
    def test_prompt_interactive_session_user_declines(self, mock_input):
        """Test user declining interactive session"""
        result = UserPrompts.prompt_interactive_session(non_interactive=False)
        assert result is False
    
    @patch('builtins.input', side_effect=['invalid', 'invalid', 'y'])
    def test_prompt_interactive_session_invalid_then_valid(self, mock_input):
        """Test prompt handling invalid input then valid"""
        result = UserPrompts.prompt_interactive_session(non_interactive=False)
        assert result is True
        assert mock_input.call_count == 3
    
    def test_prompt_conflict_detection_non_interactive_mode(self):
        """Test conflict detection prompt in non-interactive mode"""
        result = UserPrompts.prompt_conflict_detection(
            non_interactive=True,
            documents_count=1000
        )
        assert result is False
    
    @patch('builtins.input', return_value='y')
    def test_prompt_conflict_detection_user_accepts(self, mock_input):
        """Test user accepting conflict detection"""
        result = UserPrompts.prompt_conflict_detection(
            non_interactive=False,
            documents_count=500
        )
        assert result is True
    
    @patch('builtins.input', return_value='n')
    def test_prompt_conflict_detection_user_declines(self, mock_input):
        """Test user declining conflict detection"""
        result = UserPrompts.prompt_conflict_detection(
            non_interactive=False,
            documents_count=1500
        )
        assert result is False
    
    def test_estimate_conflict_time(self):
        """Test conflict time estimation"""
        assert "2-5 minutes" in UserPrompts._estimate_conflict_time(50)
        assert "5-15 minutes" in UserPrompts._estimate_conflict_time(300)
        assert "15-30 minutes" in UserPrompts._estimate_conflict_time(750)
        assert "30-60 minutes" in UserPrompts._estimate_conflict_time(1500)
    
    @patch('builtins.input', return_value='c')
    def test_prompt_threshold_not_met_continue(self, mock_input):
        """Test threshold not met - user continues"""
        result = UserPrompts.prompt_threshold_not_met(
            objective_score=0.70,
            quality_score=0.65,
            suggestions=["Improve coherence", "Add more details"]
        )
        assert result == 'continue'
    
    @patch('builtins.input', return_value='s')
    def test_prompt_threshold_not_met_skip(self, mock_input):
        """Test threshold not met - user skips"""
        result = UserPrompts.prompt_threshold_not_met(
            objective_score=0.70,
            quality_score=0.65,
            suggestions=[]
        )
        assert result == 'skip'
    
    @patch('builtins.input', return_value='e')
    def test_prompt_threshold_not_met_exit(self, mock_input):
        """Test threshold not met - user exits"""
        result = UserPrompts.prompt_threshold_not_met(
            objective_score=0.70,
            quality_score=0.65,
            suggestions=[]
        )
        assert result == 'exit'
    
    @patch('builtins.input', return_value='p')
    def test_prompt_threshold_met_proceed(self, mock_input):
        """Test threshold met - user proceeds"""
        result = UserPrompts.prompt_threshold_met(
            objective_score=0.90,
            quality_score=0.85
        )
        assert result == 'proceed'
    
    @patch('builtins.input', return_value='c')
    def test_prompt_threshold_met_continue(self, mock_input):
        """Test threshold met - user continues for higher quality"""
        result = UserPrompts.prompt_threshold_met(
            objective_score=0.90,
            quality_score=0.85
        )
        assert result == 'continue'
    
    def test_display_pipeline_header(self, capsys):
        """Test pipeline header display"""
        UserPrompts.display_pipeline_header("Interactive Engagement", "01")
        captured = capsys.readouterr()
        assert "PHASE 01" in captured.out
        assert "INTERACTIVE ENGAGEMENT" in captured.out
    
    def test_display_pipeline_footer(self, capsys):
        """Test pipeline footer display"""
        UserPrompts.display_pipeline_footer("Preprocessing", "Phase 01")
        captured = capsys.readouterr()
        assert "PHASE COMPLETE" in captured.out
        assert "PREPROCESSING" in captured.out
        assert "Phase 01" in captured.out
    
    def test_display_pipeline_footer_complete(self, capsys):
        """Test pipeline footer for completion"""
        UserPrompts.display_pipeline_footer("Conflict Detection", None)
        captured = capsys.readouterr()
        assert "ALL PIPELINE PHASES COMPLETE" in captured.out


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

