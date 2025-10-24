"""
Test Runner
Runs the complete test suite with various options
"""

import sys
import argparse
from pathlib import Path

def main():
    """Run tests with pytest"""
    
    parser = argparse.ArgumentParser(description="Run document analysis pipeline tests")
    
    parser.add_argument(
        "--suite",
        choices=["all", "unit", "integration", "e2e", "edge"],
        default="unit",
        help="Test suite to run (default: unit)"
    )
    
    parser.add_argument(
        "--coverage",
        action="store_true",
        help="Run with coverage report"
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Verbose output"
    )
    
    parser.add_argument(
        "--failfast",
        "-x",
        action="store_true",
        help="Stop on first failure"
    )
    
    parser.add_argument(
        "--slow",
        action="store_true",
        help="Include slow tests"
    )
    
    parser.add_argument(
        "--llm",
        action="store_true",
        help="Include LLM API tests (WARNING: These cost money!)"
    )
    
    args = parser.parse_args()
    
    # Build pytest command
    pytest_args = []
    
    # Select test suite
    if args.suite == "unit":
        pytest_args.append("tests/unit")
    elif args.suite == "integration":
        pytest_args.append("tests/integration")
    elif args.suite == "e2e":
        pytest_args.append("tests/e2e")
    elif args.suite == "edge":
        pytest_args.append("tests/edge_cases")
    else:  # all
        pytest_args.append("tests")
    
    # Add markers
    markers = []
    if not args.slow:
        markers.append("not slow")
    if not args.llm:
        markers.append("not llm")
    
    if markers:
        pytest_args.extend(["-m", " and ".join(markers)])
    
    # Add options
    if args.verbose:
        pytest_args.append("-v")
    
    if args.failfast:
        pytest_args.append("-x")
    
    if args.coverage:
        pytest_args.extend([
            "--cov=src",
            "--cov-report=html",
            "--cov-report=term"
        ])
    
    # Import and run pytest
    try:
        import pytest
        
        print("=" * 80)
        print("RUNNING TEST SUITE")
        print("=" * 80)
        print(f"Suite: {args.suite}")
        print(f"Coverage: {args.coverage}")
        print(f"Verbose: {args.verbose}")
        if not args.slow:
            print("Excluding: Slow tests")
        if not args.llm:
            print("Excluding: LLM API tests (use --llm to include, costs money!)")
        print("=" * 80)
        print()
        
        exit_code = pytest.main(pytest_args)
        
        print()
        print("=" * 80)
        if exit_code == 0:
            print("✓ ALL TESTS PASSED")
        else:
            print("✗ SOME TESTS FAILED")
        print("=" * 80)
        
        if args.coverage:
            print("\nCoverage report generated in: htmlcov/index.html")
        
        return exit_code
        
    except ImportError:
        print("ERROR: pytest not installed")
        print("Install with: pip install pytest pytest-asyncio pytest-cov")
        return 1


if __name__ == "__main__":
    sys.exit(main())

