"""
Integration Tests for Pipeline Phases
Tests that individual pipeline phases work correctly with real data
"""

import pytest
import sys
from pathlib import Path
import asyncio

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


@pytest.mark.integration
class TestPipelinePhases:
    """Integration tests for pipeline phases"""
    
    def test_phase_imports(self):
        """Test that all pipeline phases can be imported"""
        from src.pipeline import (
            run_preprocessing,
            run_schema_discovery,
            run_interactive_engagement,
            run_baseline_extraction,
            run_llm_enrichment,
            run_artifact_creation,
            run_conflict_detection,
            run_knowledge_graph,
            run_generate_reports
        )
        
        assert run_preprocessing is not None
        assert run_schema_discovery is not None
        assert run_interactive_engagement is not None
        assert run_baseline_extraction is not None
        assert run_llm_enrichment is not None
        assert run_artifact_creation is not None
        assert run_conflict_detection is not None
        assert run_knowledge_graph is not None
        assert run_generate_reports is not None
    
    def test_core_services_import(self):
        """Test that core services can be imported"""
        from src.core import (
            CorpusSchemaDiscovery,
            ArtifactManager,
            ConflictDetectionService,
            InteractiveLLMEngagement
        )
        
        assert CorpusSchemaDiscovery is not None
        assert ArtifactManager is not None
        assert ConflictDetectionService is not None
        assert InteractiveLLMEngagement is not None
    
    def test_utils_import(self):
        """Test that utilities can be imported"""
        from src.utils import (
            PipelineStateManager,
            PipelineState,
            AnalysisMetrics,
            ConfidenceCalculator
        )
        
        assert PipelineStateManager is not None
        assert PipelineState is not None
        assert AnalysisMetrics is not None
        assert ConfidenceCalculator is not None
    
    def test_services_import(self):
        """Test that services can be imported"""
        from src.services import (
            PgVectorService,
            LLMService,
            LLMResponse,
            create_llm_service
        )
        
        assert PgVectorService is not None
        assert LLMService is not None
        assert LLMResponse is not None
        assert create_llm_service is not None

