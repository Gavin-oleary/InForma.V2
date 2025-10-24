"""
Pytest Configuration and Shared Fixtures
Provides common test fixtures and configuration for all tests
"""

import pytest
import asyncio
import sys
from pathlib import Path
from typing import Dict, Any
import tempfile
import shutil

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def temp_dir():
    """Create temporary directory for test files"""
    temp_path = Path(tempfile.mkdtemp())
    yield temp_path
    shutil.rmtree(temp_path, ignore_errors=True)


@pytest.fixture
def sample_config() -> Dict[str, Any]:
    """Sample configuration for testing"""
    return {
        "source": {
            "directory": "test_docs",
            "supported_formats": ["pdf", "docx", "txt", "md"],
            "recursive": True
        },
        "llm": {
            "primary_provider": "claude",
            "model": {
                "claude": "claude-sonnet-4-5-20250929",
                "openai": "gpt-4-turbo-preview",
                "azure": "gpt-4"
            }
        },
        "processing": {
            "batch_size": 5,
            "max_workers": 2,
            "chunk_size": 1000,
            "chunk_overlap": 100
        },
        "pipeline": {
            "schema_discovery": {
                "sample_size": 10
            },
            "llm_enrichment": {
                "batch_size": 3,
                "max_batches": 2
            }
        }
    }


@pytest.fixture
def sample_documents():
    """Sample document data for testing"""
    from src.core.document_processor import Document
    
    return [
        Document(
            id="doc1",
            filename="test_doc_1.txt",
            path="/test/doc1.txt",
            content="This is a test document about the Alpha System. It references the Beta Component.",
            file_type="txt",
            metadata={"department": "Engineering"}
        ),
        Document(
            id="doc2",
            filename="test_doc_2.txt",
            path="/test/doc2.txt",
            content="The Beta Component implements the Gamma Standard for data processing.",
            file_type="txt",
            metadata={"department": "Engineering"}
        ),
        Document(
            id="doc3",
            filename="test_doc_3.txt",
            path="/test/doc3.txt",
            content="Project requirements specify the Delta System must support 1000 concurrent users.",
            file_type="txt",
            metadata={"department": "Requirements"}
        )
    ]


@pytest.fixture
def sample_taxonomy():
    """Sample taxonomy for testing"""
    return {
        "entity_types": [
            {
                "name": "System",
                "description": "Software or hardware system",
                "examples": ["Alpha System", "Delta System"],
                "patterns": [".*System$", ".*Platform$"]
            },
            {
                "name": "Component",
                "description": "A component of a system",
                "examples": ["Beta Component"],
                "patterns": [".*Component$", ".*Module$"]
            },
            {
                "name": "Standard",
                "description": "A standard or specification",
                "examples": ["Gamma Standard"],
                "patterns": [".*Standard$", ".*Specification$"]
            }
        ],
        "relationship_types": [
            "REFERENCES",
            "IMPLEMENTS",
            "SUPPORTS",
            "CONTAINS"
        ],
        "departments": [
            "Engineering",
            "Requirements",
            "Architecture"
        ]
    }


@pytest.fixture
def mock_llm_response():
    """Mock LLM response for testing without API calls"""
    from src.services.llm_service import LLMResponse
    
    return LLMResponse(
        content="This is a mock LLM response for testing purposes.",
        model="test-model",
        provider="mock",
        tokens_used=100,
        cost=0.001,
        metadata={"test": True}
    )


@pytest.fixture
def sample_entities():
    """Sample extracted entities for testing"""
    return [
        {
            "text": "Alpha System",
            "type": "System",
            "confidence": 0.95,
            "source_doc": "doc1",
            "provenance": "filename_extraction"
        },
        {
            "text": "Beta Component",
            "type": "Component",
            "confidence": 0.90,
            "source_doc": "doc1",
            "provenance": "keyword_extraction"
        },
        {
            "text": "Gamma Standard",
            "type": "Standard",
            "confidence": 0.85,
            "source_doc": "doc2",
            "provenance": "llm_extraction"
        }
    ]


@pytest.fixture
def sample_conflicts():
    """Sample conflicts for testing"""
    from src.core.conflict_detector import Conflict
    
    return [
        Conflict(
            type="contradiction",
            severity="high",
            doc1_id="doc1",
            doc2_id="doc2",
            description="Conflicting requirements for user capacity",
            evidence=[
                "Doc1: System must support 500 users",
                "Doc2: System must support 1000 users"
            ],
            suggested_resolution="Clarify user capacity requirements",
            confidence=0.92,
            detected_by="llm_based"
        ),
        Conflict(
            type="missing_reference",
            severity="medium",
            doc1_id="doc1",
            doc2_id="doc3",
            description="Referenced document not found",
            evidence=["Doc1 references 'Appendix B' which doesn't exist"],
            suggested_resolution="Add missing appendix or remove reference",
            confidence=0.88,
            detected_by="rule_based"
        )
    ]


@pytest.fixture
def create_test_files(temp_dir):
    """Create test files in temporary directory"""
    def _create_files(file_contents: Dict[str, str]):
        """
        Create test files
        
        Args:
            file_contents: Dict mapping filenames to content
        """
        files = []
        for filename, content in file_contents.items():
            filepath = temp_dir / filename
            filepath.parent.mkdir(parents=True, exist_ok=True)
            filepath.write_text(content, encoding='utf-8')
            files.append(filepath)
        return files
    
    return _create_files


# Test markers
def pytest_configure(config):
    """Register custom markers"""
    config.addinivalue_line(
        "markers", "unit: Unit tests for individual components"
    )
    config.addinivalue_line(
        "markers", "integration: Integration tests for multiple components"
    )
    config.addinivalue_line(
        "markers", "e2e: End-to-end tests for full pipeline"
    )
    config.addinivalue_line(
        "markers", "slow: Tests that take a long time to run"
    )
    config.addinivalue_line(
        "markers", "llm: Tests that make actual LLM API calls (costly)"
    )
    config.addinivalue_line(
        "markers", "edge_case: Tests for edge cases and error handling"
    )

