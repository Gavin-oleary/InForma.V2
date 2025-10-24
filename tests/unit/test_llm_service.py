"""
Unit Tests for LLM Service
Tests LLM provider initialization, response handling, and cost calculation
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.services.llm_service import LLMService, LLMResponse, create_llm_service


@pytest.mark.unit
class TestLLMService:
    """Test suite for LLMService"""
    
    def test_llm_response_creation(self):
        """Test LLMResponse dataclass creation"""
        response = LLMResponse(
            content="Test response",
            model="test-model",
            provider="test",
            tokens_used=100,
            cost=0.001
        )
        
        assert response.content == "Test response"
        assert response.model == "test-model"
        assert response.provider == "test"
        assert response.tokens_used == 100
        assert response.cost == 0.001
    
    def test_claude_cost_calculation(self):
        """Test Claude cost calculation"""
        service = LLMService(provider="claude")
        
        cost = service._calculate_claude_cost(
            input_tokens=1000,
            output_tokens=500,
            model="claude-sonnet-4-5-20250929"
        )
        
        # Cost should be: (1000/1M * $3) + (500/1M * $15) = $0.003 + $0.0075 = $0.0105
        expected_cost = 0.0105
        assert abs(cost - expected_cost) < 0.0001
    
    def test_openai_cost_calculation(self):
        """Test OpenAI cost calculation (without initialization)"""
        # Create service with mock API key to avoid initialization error
        import os
        os.environ['OPENAI_API_KEY'] = 'test-key-for-testing'
        
        try:
            service = LLMService(provider="openai", api_key="test-key")
            
            cost = service._calculate_openai_cost(
                prompt_tokens=1000,
                completion_tokens=500,
                model="gpt-4-turbo-preview"
            )
            
            # Cost should be: (1000/1M * $10) + (500/1M * $30) = $0.01 + $0.015 = $0.025
            expected_cost = 0.025
            assert abs(cost - expected_cost) < 0.0001
        finally:
            # Clean up
            if 'OPENAI_API_KEY' in os.environ:
                del os.environ['OPENAI_API_KEY']
    
    def test_unsupported_provider(self):
        """Test that unsupported provider raises error"""
        with pytest.raises(ValueError, match="Unsupported provider"):
            LLMService(provider="invalid_provider")
    
    def test_get_usage_stats(self):
        """Test usage statistics tracking"""
        service = LLMService(provider="claude")
        
        # Simulate some usage
        service.total_tokens = 5000
        service.total_cost = 0.015
        
        stats = service.get_usage_stats()
        
        assert stats["provider"] == "claude"
        assert stats["total_tokens"] == 5000
        assert stats["total_cost"] == 0.015
    
    @pytest.mark.edge_case
    def test_zero_tokens_cost(self):
        """Test cost calculation with zero tokens"""
        service = LLMService(provider="claude")
        
        cost = service._calculate_claude_cost(
            input_tokens=0,
            output_tokens=0,
            model="claude-sonnet-4-5-20250929"
        )
        
        assert cost == 0.0
    
    @pytest.mark.edge_case
    def test_large_token_count(self):
        """Test cost calculation with very large token count"""
        service = LLMService(provider="claude")
        
        # 10 million tokens
        cost = service._calculate_claude_cost(
            input_tokens=10_000_000,
            output_tokens=5_000_000,
            model="claude-sonnet-4-5-20250929"
        )
        
        # Should be: (10M/1M * $3) + (5M/1M * $15) = $30 + $75 = $105
        expected_cost = 105.0
        assert abs(cost - expected_cost) < 0.01
    
    def test_create_llm_service_factory(self):
        """Test LLM service factory function"""
        config = {
            "llm": {
                "primary_provider": "claude",
                "model": {
                    "claude": "claude-sonnet-4-5-20250929"
                }
            }
        }
        
        service = create_llm_service(config)
        
        assert isinstance(service, LLMService)
        assert service.provider == "claude"
        assert service.model == "claude-sonnet-4-5-20250929"

