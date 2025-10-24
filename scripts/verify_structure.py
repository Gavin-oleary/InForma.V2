"""
Verify Project Structure
Tests that all modules can be imported correctly after reorganization
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

def test_imports():
    """Test that all critical imports work"""
    
    print("Testing project structure...")
    print("=" * 80)
    
    tests_passed = 0
    tests_failed = 0
    
    # Test core imports
    print("\n[Core] Testing core imports...")
    try:
        from src.core.schema_discovery import CorpusSchemaDiscovery
        print("  [OK] CorpusSchemaDiscovery")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] CorpusSchemaDiscovery: {e}")
        tests_failed += 1
    
    try:
        from src.core.artifact_manager import ArtifactManager
        print("  [OK] ArtifactManager")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] ArtifactManager: {e}")
        tests_failed += 1
    
    try:
        from src.core.conflict_detector import ConflictDetectionService
        print("  [OK] ConflictDetectionService")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] ConflictDetectionService: {e}")
        tests_failed += 1
    
    try:
        from src.core.llm_engagement import InteractiveLLMEngagement
        print("  [OK] InteractiveLLMEngagement")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] InteractiveLLMEngagement: {e}")
        tests_failed += 1
    
    try:
        from src.core.document_processor import DistributedDocumentAnalyzer
        print("  [OK] DistributedDocumentAnalyzer")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] DistributedDocumentAnalyzer: {e}")
        tests_failed += 1
    
    # Test utils imports
    print("\n[Utils] Testing utils imports...")
    try:
        from src.utils.state_manager import PipelineStateManager
        print("  [OK] PipelineStateManager")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] PipelineStateManager: {e}")
        tests_failed += 1
    
    try:
        from src.utils.metrics_tracker import AnalysisMetrics
        print("  [OK] AnalysisMetrics")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] AnalysisMetrics: {e}")
        tests_failed += 1
    
    try:
        from src.utils.confidence_calculator import ConfidenceCalculator
        print("  [OK] ConfidenceCalculator")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] ConfidenceCalculator: {e}")
        tests_failed += 1
    
    # Test services imports
    print("\n[Services] Testing services imports...")
    try:
        from src.services.vector_service import PgVectorService
        print("  [OK] PgVectorService")
        tests_passed += 1
    except Exception as e:
        print(f"  [FAIL] PgVectorService: {e}")
        tests_failed += 1
    
    # Test pipeline imports
    print("\n[Pipeline] Testing pipeline imports...")
    pipeline_phases = [
        "phase_00_preprocessing",
        "phase_01_schema_discovery",
        "phase_02_interactive_engagement",
        "phase_03_baseline_extraction",
        "phase_04_llm_enrichment",
        "phase_05_artifact_creation",
        "phase_07_conflict_detection",
        "phase_08_knowledge_graph",
        "phase_09_generate_reports",
    ]
    
    for phase in pipeline_phases:
        try:
            module = __import__(f"src.pipeline.{phase}", fromlist=[phase])
            print(f"  ✓ {phase}")
            tests_passed += 1
        except Exception as e:
            print(f"  [FAIL] {phase}: {e}")
            tests_failed += 1
    
    # Summary
    print("\n" + "=" * 80)
    print(f"Tests Passed: {tests_passed}")
    print(f"Tests Failed: {tests_failed}")
    print("=" * 80)
    
    if tests_failed == 0:
        print("\n[SUCCESS] All imports successful! Project structure is valid.")
        return 0
    else:
        print(f"\n[FAILED] {tests_failed} import(s) failed. Please check errors above.")
        return 1

if __name__ == "__main__":
    exit_code = test_imports()
    sys.exit(exit_code)

