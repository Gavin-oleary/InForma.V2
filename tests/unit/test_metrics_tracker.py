"""
Unit Tests for Metrics Tracker
Tests metrics collection, LLM usage tracking, and cost calculation
"""

import pytest
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.metrics_tracker import AnalysisMetrics


@pytest.mark.unit
class TestMetricsTracker:
    """Test suite for AnalysisMetrics"""
    
    def test_initialization(self):
        """Test metrics initialization"""
        metrics = AnalysisMetrics()
        assert metrics is not None
        assert metrics.documents_processed == 0
        assert metrics.llm_cost_estimate == 0.0
        assert metrics.llm_calls_made == 0
    
    def test_document_processing(self):
        """Test document processing metrics"""
        metrics = AnalysisMetrics()
        
        # Simulate processing documents
        metrics.documents_processed = 3
        metrics.documents_with_llm_enrichment = 2
        metrics.documents_baseline_only = 1
        
        assert metrics.documents_processed == 3
        assert metrics.documents_with_llm_enrichment == 2
        assert metrics.documents_baseline_only == 1
    
    def test_log_llm_call(self):
        """Test LLM call logging"""
        metrics = AnalysisMetrics()
        
        metrics.log_llm_call(
            tokens_in=800,
            tokens_out=200,
            is_batch=True
        )
        
        assert metrics.llm_calls_made == 1
        assert metrics.llm_tokens_input == 800
        assert metrics.llm_tokens_output == 200
        assert metrics.llm_batch_calls == 1
        assert metrics.llm_single_calls == 0
    
    def test_log_multiple_llm_calls(self):
        """Test logging multiple LLM calls"""
        metrics = AnalysisMetrics()
        
        metrics.log_llm_call(tokens_in=1000, tokens_out=500, is_batch=True)
        metrics.log_llm_call(tokens_in=800, tokens_out=300, is_batch=True)
        metrics.log_llm_call(tokens_in=500, tokens_out=200, is_batch=False)
        
        assert metrics.llm_calls_made == 3
        assert metrics.llm_tokens_input == 2300
        assert metrics.llm_tokens_output == 1000
        assert metrics.llm_batch_calls == 2
        assert metrics.llm_single_calls == 1
    
    def test_entity_tracking(self):
        """Test entity tracking"""
        metrics = AnalysisMetrics()
        
        metrics.total_entities_extracted = 10
        metrics.entities_by_source["filename"] = 3
        metrics.entities_by_source["llm_batch"] = 7
        
        assert metrics.total_entities_extracted == 10
        assert metrics.entities_by_source["filename"] == 3
        assert metrics.entities_by_source["llm_batch"] == 7
    
    def test_conflict_tracking(self):
        """Test conflict tracking"""
        metrics = AnalysisMetrics()
        
        metrics.conflicts_detected = 5
        metrics.conflicts_by_type["contradiction"] = 2
        metrics.conflicts_by_severity["high"] = 3
        
        assert metrics.conflicts_detected == 5
        assert metrics.conflicts_by_type["contradiction"] == 2
        assert metrics.conflicts_by_severity["high"] == 3
    
    def test_phase_timing(self):
        """Test phase timing tracking"""
        import time
        metrics = AnalysisMetrics()
        
        metrics.start_phase("test_phase")
        time.sleep(0.1)  # Sleep for 100ms
        metrics.end_phase("test_phase")
        
        assert "test_phase" in metrics.phase_timings
        assert metrics.phase_timings["test_phase"] > 0.09  # At least 90ms
        assert metrics.phase_timings["test_phase"] < 0.5  # Less than 500ms
    
    @pytest.mark.edge_case
    def test_failed_llm_call(self):
        """Test logging failed LLM calls"""
        metrics = AnalysisMetrics()
        
        metrics.log_llm_call(tokens_in=100, tokens_out=0, failed=True)
        
        assert metrics.llm_calls_made == 1
        assert metrics.llm_failures == 1
    
    @pytest.mark.edge_case
    def test_zero_tokens(self):
        """Test logging with zero tokens"""
        metrics = AnalysisMetrics()
        
        metrics.log_llm_call(tokens_in=0, tokens_out=0)
        
        assert metrics.llm_calls_made == 1
        assert metrics.llm_tokens_input == 0
        assert metrics.llm_tokens_output == 0

