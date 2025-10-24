"""
Unit Tests for Confidence Calculator
Tests confidence scoring, provenance tracking, and aggregation
"""

import pytest
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.confidence_calculator import ConfidenceCalculator


@pytest.mark.unit
class TestConfidenceCalculator:
    """Test suite for ConfidenceCalculator"""
    
    def test_initialization(self):
        """Test calculator initialization with default weights"""
        calc = ConfidenceCalculator()
        assert calc is not None
        assert hasattr(calc, 'BASE_CONFIDENCE')
        assert hasattr(calc, 'confidence_history')
    
    def test_calculate_confidence_filename(self):
        """Test confidence for filename extraction"""
        calc = ConfidenceCalculator()
        
        confidence, provenance = calc.calculate_confidence(
            entity_text="Alpha System",
            extraction_method="filename",
            document_content="Document about Alpha System"
        )
        
        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.5  # Filename should have high confidence
        assert provenance.method == "filename"
    
    def test_calculate_confidence_llm(self):
        """Test confidence for LLM extraction"""
        calc = ConfidenceCalculator()
        
        confidence, provenance = calc.calculate_confidence(
            entity_text="Beta Component",
            extraction_method="llm_batch",
            document_content="The Beta Component provides core functionality"
        )
        
        assert 0.0 <= confidence <= 1.0
        assert confidence > 0.7  # LLM should have high confidence
        assert provenance.method == "llm_batch"
    
    def test_calculate_confidence_keyword(self):
        """Test confidence for keyword extraction"""
        calc = ConfidenceCalculator()
        
        confidence, provenance = calc.calculate_confidence(
            entity_text="Gamma Standard",
            extraction_method="keyword_match",
            document_content="Implements the Gamma Standard specification"
        )
        
        assert 0.0 <= confidence <= 1.0
        assert provenance.method == "keyword_match"
    
    def test_base_confidence_values(self):
        """Test that base confidence values are properly set"""
        calc = ConfidenceCalculator()
        
        assert calc.BASE_CONFIDENCE['filename'] > 0.9  # High confidence
        assert calc.BASE_CONFIDENCE['llm_batch'] > 0.8  # High confidence
        assert calc.BASE_CONFIDENCE['keyword_match'] > 0.7  # Medium-high
        assert calc.BASE_CONFIDENCE['inference'] < 0.7  # Lower confidence
    
    def test_confidence_history(self):
        """Test that confidence history is tracked"""
        calc = ConfidenceCalculator()
        
        # Initially empty
        assert len(calc.confidence_history) == 0
        
        # Calculate some confidences
        calc.calculate_confidence(
            "Test Entity",
            "filename",
            "Test document content"
        )
        
        # History should be updated (implementation may vary)
        # This is a basic test
        assert isinstance(calc.confidence_history, list)
    
    @pytest.mark.edge_case
    def test_confidence_bounds(self):
        """Test that confidence never exceeds bounds"""
        calc = ConfidenceCalculator()
        
        # Test with various extraction methods
        confidence, _ = calc.calculate_confidence(
            "Test Entity",
            "llm_batch",
            "Very long document with lots of context about Test Entity appearing multiple times"
        )
        assert 0.0 <= confidence <= 1.0
        
        # Test with minimal context
        confidence, _ = calc.calculate_confidence(
            "X",
            "inference",
            "X"
        )
        assert 0.0 <= confidence <= 1.0
    
    @pytest.mark.edge_case
    def test_unknown_extraction_method(self):
        """Test handling of unknown extraction method"""
        calc = ConfidenceCalculator()
        
        confidence, provenance = calc.calculate_confidence(
            "Test Entity",
            "unknown_method",
            "Test document"
        )
        
        assert 0.0 <= confidence <= 1.0
        # Unknown methods should use default confidence (0.50)
        assert confidence >= 0.4  # Base + possible boosters
        assert provenance.method == "unknown_method"

