# Testing Guide

Comprehensive testing framework for the Document Analysis Pipeline.

## Overview

The test suite is organized into four categories:

1. **Unit Tests** (`tests/unit/`) - Fast, isolated tests for individual components
2. **Integration Tests** (`tests/integration/`) - Tests for component interactions
3. **End-to-End Tests** (`tests/e2e/`) - Full pipeline tests with real data
4. **Edge Cases** (`tests/edge_cases/`) - Boundary conditions and error handling

## Quick Start

### Install Test Dependencies

```bash
pip install pytest pytest-asyncio pytest-cov pytest-mock
```

Or install everything from requirements.txt:

```bash
pip install -r requirements.txt
```

### Run All Unit Tests

```bash
python run_tests.py --suite unit
```

### Run All Tests with Coverage

```bash
python run_tests.py --suite all --coverage
```

### Run Verbose

```bash
python run_tests.py --suite unit --verbose
```

## Test Runner Options

The `run_tests.py` script provides various options:

```bash
python run_tests.py [options]

Options:
  --suite {all,unit,integration,e2e,edge}
                        Test suite to run (default: unit)
  --coverage            Run with coverage report
  --verbose, -v         Verbose output
  --failfast, -x        Stop on first failure
  --slow                Include slow tests
  --llm                 Include LLM API tests (WARNING: Costs money!)
```

### Examples

```bash
# Fast unit tests only
python run_tests.py --suite unit

# All tests with coverage
python run_tests.py --suite all --coverage

# Integration tests, verbose
python run_tests.py --suite integration --verbose

# Edge cases, fail fast
python run_tests.py --suite edge --failfast

# Everything including slow tests
python run_tests.py --suite all --slow

# Include LLM tests (COSTS MONEY!)
python run_tests.py --suite all --llm
```

## Using pytest Directly

You can also use pytest directly for more control:

```bash
# Run specific test file
pytest tests/unit/test_confidence_calculator.py

# Run specific test
pytest tests/unit/test_confidence_calculator.py::TestConfidenceCalculator::test_initialization

# Run tests matching pattern
pytest -k "confidence"

# Run with markers
pytest -m unit
pytest -m "unit and not slow"
pytest -m "integration or e2e"

# Verbose output
pytest -v tests/unit

# Stop on first failure
pytest -x tests/

# Show local variables on failure
pytest -l tests/

# Run last failed tests
pytest --lf

# Coverage report
pytest --cov=src --cov-report=html tests/
```

## Test Organization

### Unit Tests (`tests/unit/`)

Fast tests that test individual components in isolation.

**Current Tests:**
- `test_confidence_calculator.py` - Confidence scoring logic
- `test_metrics_tracker.py` - Metrics collection
- `test_llm_service.py` - LLM provider integration

**What to Add:**
- Document processor tests
- Schema discovery tests
- Artifact manager tests
- Conflict detector tests

### Integration Tests (`tests/integration/`)

Tests that verify multiple components work together.

**Current Tests:**
- `test_pipeline_phases.py` - Phase imports and basic integration

**What to Add:**
- Phase-to-phase data flow
- Database integration tests
- LLM service with real providers (mocked)

### End-to-End Tests (`tests/e2e/`)

Full pipeline tests with realistic data.

**Current Tests:**
- `test_small_corpus.py` - Complete pipeline with minimal documents

**What to Add:**
- Medium corpus test (50-100 docs)
- Large corpus test (500+ docs, marked as slow)
- Multi-format document test

### Edge Case Tests (`tests/edge_cases/`)

Tests for unusual inputs and error conditions.

**Current Tests:**
- Empty documents
- Very large documents
- Special characters in filenames
- Unicode content
- Missing directories
- Circular references
- Duplicate documents
- Malformed metadata

**What to Add:**
- Corrupted files
- Network failures (for LLM calls)
- Database connection failures
- Out of memory scenarios

## Writing New Tests

### Basic Test Template

```python
import pytest
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.your_module import YourClass


@pytest.mark.unit
class TestYourClass:
    """Test suite for YourClass"""
    
    def test_initialization(self):
        """Test basic initialization"""
        obj = YourClass()
        assert obj is not None
    
    def test_some_method(self):
        """Test some_method"""
        obj = YourClass()
        result = obj.some_method(input_data)
        assert result == expected_output
    
    @pytest.mark.edge_case
    def test_edge_case(self):
        """Test edge case handling"""
        obj = YourClass()
        # Test with unusual input
        with pytest.raises(ValueError):
            obj.some_method(invalid_input)
```

### Async Test Template

```python
@pytest.mark.asyncio
async def test_async_function():
    """Test async function"""
    result = await some_async_function()
    assert result is not None
```

### Using Fixtures

```python
@pytest.fixture
def sample_data():
    """Provide sample data for tests"""
    return {
        "key": "value",
        "count": 42
    }

def test_with_fixture(sample_data):
    """Test using fixture"""
    assert sample_data["count"] == 42
```

### Parameterized Tests

```python
@pytest.mark.parametrize("input,expected", [
    ("hello", "HELLO"),
    ("world", "WORLD"),
    ("test", "TEST"),
])
def test_uppercase(input, expected):
    """Test uppercase conversion"""
    assert input.upper() == expected
```

## Test Markers

Use markers to categorize tests:

```python
@pytest.mark.unit        # Fast unit test
@pytest.mark.integration # Integration test
@pytest.mark.e2e         # End-to-end test
@pytest.mark.slow        # Takes >1 second
@pytest.mark.llm         # Makes LLM API call (costs money)
@pytest.mark.edge_case   # Tests edge cases
```

Run specific markers:

```bash
# Only unit tests
pytest -m unit

# Unit tests that aren't slow
pytest -m "unit and not slow"

# Integration or e2e tests
pytest -m "integration or e2e"
```

## Mocking

### Mock LLM Calls

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.unit
async def test_with_mocked_llm():
    """Test without making actual LLM calls"""
    
    with patch('src.services.llm_service.LLMService.generate') as mock_generate:
        mock_generate.return_value = AsyncMock(
            content="Mocked response",
            tokens_used=100,
            cost=0.001
        )
        
        # Your test code here
        result = await some_function_that_uses_llm()
        assert "Mocked" in result
```

### Mock Database Connections

```python
@pytest.mark.unit
def test_with_mocked_db():
    """Test without actual database"""
    
    with patch('src.services.vector_service.PgVectorService.connect') as mock_connect:
        mock_connect.return_value = True
        
        # Your test code here
        pass
```

## Coverage

### Generate Coverage Report

```bash
python run_tests.py --suite all --coverage
```

Or with pytest:

```bash
pytest --cov=src --cov-report=html --cov-report=term tests/
```

### View Coverage

```bash
# Open in browser (Windows)
start htmlcov/index.html

# Or Linux/Mac
open htmlcov/index.html
```

### Coverage Goals

- **Unit Tests**: Aim for >80% coverage
- **Integration Tests**: >60% coverage
- **Overall**: >70% coverage

## Continuous Integration

### GitHub Actions Template

```yaml
# .github/workflows/tests.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        python run_tests.py --suite all --coverage
    
    - name: Upload coverage
      uses: codecov/codecov-action@v2
```

## Best Practices

### 1. Test Naming

```python
# Good
def test_calculate_confidence_with_valid_input():
    pass

# Bad
def test1():
    pass
```

### 2. One Assert Per Test (Usually)

```python
# Prefer this
def test_user_creation():
    user = create_user("test")
    assert user.name == "test"

def test_user_validation():
    user = create_user("test")
    assert user.is_valid()

# Over this
def test_user():
    user = create_user("test")
    assert user.name == "test"
    assert user.is_valid()
    assert user.id is not None
```

### 3. Use Fixtures for Setup

```python
@pytest.fixture
def configured_analyzer():
    """Provide pre-configured analyzer"""
    analyzer = DocumentAnalyzer(config)
    analyzer.initialize()
    return analyzer

def test_analysis(configured_analyzer):
    """Test uses configured analyzer"""
    result = configured_analyzer.analyze()
    assert result is not None
```

### 4. Test Both Success and Failure

```python
def test_valid_input():
    """Test with valid input"""
    result = process(valid_input)
    assert result == expected

def test_invalid_input():
    """Test with invalid input"""
    with pytest.raises(ValueError):
        process(invalid_input)
```

### 5. Avoid Test Interdependence

```python
# Bad - tests depend on each other
class TestBad:
    shared_state = None
    
    def test_create(self):
        self.shared_state = create()
    
    def test_use(self):
        # Fails if test_create doesn't run first!
        use(self.shared_state)

# Good - tests are independent
class TestGood:
    def test_create(self):
        state = create()
        assert state is not None
    
    def test_use(self):
        state = create()  # Create fresh state
        result = use(state)
        assert result
```

## Troubleshooting

### Import Errors

```python
# Add project root to path
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))
```

### Async Tests Not Running

```bash
# Install pytest-asyncio
pip install pytest-asyncio

# Use decorator
@pytest.mark.asyncio
async def test_async():
    pass
```

### Tests Running Too Slow

```bash
# Run only fast tests
pytest -m "not slow"

# Or use run_tests.py
python run_tests.py --suite unit  # Fast by default
```

### Coverage Not Working

```bash
# Install pytest-cov
pip install pytest-cov

# Run with --cov
pytest --cov=src tests/
```

## Next Steps

1. **Run existing tests**: `python run_tests.py --suite unit`
2. **Check coverage**: `python run_tests.py --suite all --coverage`
3. **Add tests for your code**: Start with unit tests
4. **Run before committing**: Make sure all tests pass
5. **Set up CI**: Use GitHub Actions or similar

## Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [Pytest-asyncio](https://pytest-asyncio.readthedocs.io/)
- [Coverage.py](https://coverage.readthedocs.io/)
- [Testing Best Practices](https://docs.python-guide.org/writing/tests/)

---

**Happy Testing!** 🧪

