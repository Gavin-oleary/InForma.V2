"""
End-to-End Tests with Small Corpus
Tests the entire pipeline with a minimal document set
"""

import pytest
import sys
from pathlib import Path
import asyncio

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


@pytest.mark.e2e
@pytest.mark.slow
class TestSmallCorpus:
    """End-to-end tests with small document corpus"""
    
    @pytest.fixture
    def small_corpus(self, create_test_files, temp_dir):
        """Create a small test corpus"""
        files = {
            "doc1.txt": "The Alpha System provides core functionality for data processing.",
            "doc2.txt": "Beta Component implements the Gamma Standard for encryption.",
            "doc3.md": "# Requirements\n\nThe Delta System must support 1000 concurrent users.",
            "subdir/doc4.txt": "The Alpha System references the Beta Component for security."
        }
        
        return create_test_files(files)
    
    def test_document_discovery(self, small_corpus, temp_dir):
        """Test that all documents are discovered"""
        from src.core.document_processor import DistributedDocumentAnalyzer
        
        analyzer = DistributedDocumentAnalyzer(str(temp_dir))
        docs = analyzer.discover_documents()
        
        assert len(docs) >= 4  # At least 4 documents
        
        # Check file types
        file_types = {doc.file_type for doc in docs}
        assert "txt" in file_types or "md" in file_types
    
    @pytest.mark.skip(reason="Requires actual LLM API, use with caution")
    @pytest.mark.llm
    async def test_full_pipeline_minimal(self, small_corpus, temp_dir, sample_config):
        """
        Test minimal pipeline run (COSTLY - makes real LLM calls)
        This test is skipped by default to avoid API costs
        """
        from src.utils.state_manager import PipelineStateManager
        from src.utils.metrics_tracker import AnalysisMetrics
        
        # Create output directory
        output_dir = temp_dir / "output"
        output_dir.mkdir()
        
        # Initialize
        state_manager = PipelineStateManager(output_dir)
        metrics = AnalysisMetrics()
        
        # Run pipeline phases (in order)
        # This would actually run the pipeline phases
        # Skipped by default to avoid LLM costs
        
        pass

