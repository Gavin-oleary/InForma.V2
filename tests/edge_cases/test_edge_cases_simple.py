"""
Simplified Edge Case Tests
Basic edge case tests that don't require full document analyzer
"""

import pytest
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


@pytest.mark.edge_case
class TestSimpleEdgeCases:
    """Simple edge case tests"""
    
    def test_document_with_minimal_data(self):
        """Test document creation with minimal data"""
        from src.core.document_processor import Document
        
        doc = Document(
            id="test",
            path="/test.txt",
            filename="test.txt",
            file_type="txt",
            content="",
            metadata={}
        )
        
        assert doc.id == "test"
        assert doc.content == ""
        assert len(doc.entities) == 0
    
    def test_document_with_special_characters(self):
        """Test document with Unicode content"""
        from src.core.document_processor import Document
        
        doc = Document(
            id="unicode_doc",
            path="/unicode.txt",
            filename="unicode.txt",
            file_type="txt",
            content="Hello 世界 🌍 Привет مرحبا",
            metadata={}
        )
        
        assert "世界" in doc.content
        assert "🌍" in doc.content
    
    def test_document_with_none_metadata(self):
        """Test document with None values in metadata"""
        from src.core.document_processor import Document
        
        doc = Document(
            id="test",
            path="/test.txt",
            filename="test.txt",
            file_type="txt",
            content="Content",
            metadata={"key": None, "empty": ""}
        )
        
        assert doc.metadata["key"] is None
        assert doc.metadata["empty"] == ""
    
    def test_confidence_calculator_with_empty_input(self):
        """Test confidence calculator with empty input"""
        from src.utils.confidence_calculator import ConfidenceCalculator
        
        calc = ConfidenceCalculator()
        
        # Empty entity text
        confidence, provenance = calc.calculate_confidence(
            entity_text="",
            extraction_method="filename",
            document_content="Some content"
        )
        
        assert 0.0 <= confidence <= 1.0
    
    def test_metrics_with_extreme_values(self):
        """Test metrics with very large numbers"""
        from src.utils.metrics_tracker import AnalysisMetrics
        
        metrics = AnalysisMetrics()
        
        # Very large token count
        metrics.log_llm_call(
            tokens_in=1_000_000,
            tokens_out=500_000,
            is_batch=True
        )
        
        assert metrics.llm_tokens_input == 1_000_000
        assert metrics.llm_tokens_output == 500_000
    
    def test_conflict_with_missing_data(self):
        """Test conflict with minimal data"""
        from src.core.conflict_detector import Conflict
        
        conflict = Conflict(
            type="test",
            severity="low",
            doc1_id="doc1",
            doc2_id="doc2",
            description="Test conflict",
            evidence=[]
        )
        
        assert conflict.type == "test"
        assert len(conflict.evidence) == 0

