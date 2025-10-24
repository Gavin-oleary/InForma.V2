"""
Pre-Flight Check Script
Validates that all prerequisites are met before running the pipeline
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def check_section(title):
    """Print section header"""
    print(f"\n{'='*80}")
    print(f"{title}")
    print(f"{'='*80}")


def check_item(description, check_func):
    """Check an item and print result"""
    try:
        result = check_func()
        if result:
            print(f"  [OK] {description}")
            return True
        else:
            print(f"  [FAIL] {description}")
            return False
    except Exception as e:
        print(f"  [ERROR] {description}")
        print(f"         {str(e)}")
        return False


def main():
    """Run all pre-flight checks"""
    
    print("="*80)
    print("PRE-FLIGHT CHECKLIST")
    print("="*80)
    print("\nChecking prerequisites for pipeline execution...\n")
    
    checks_passed = 0
    checks_failed = 0
    checks_warned = 0
    
    # ========================================================================
    # 1. Python Environment
    # ========================================================================
    check_section("1. Python Environment")
    
    if check_item("Python 3.11+", lambda: sys.version_info >= (3, 11)):
        checks_passed += 1
    else:
        checks_failed += 1
        print(f"       Current version: {sys.version_info.major}.{sys.version_info.minor}")
    
    # Check core packages
    packages = [
        ("anthropic", "Anthropic Claude"),
        ("openai", "OpenAI API"),
        ("neo4j", "Neo4j driver"),
        ("psycopg2", "PostgreSQL driver"),
        ("sentence_transformers", "Sentence Transformers"),
        ("spacy", "spaCy NLP"),
        ("yaml", "PyYAML"),
    ]
    
    for package, name in packages:
        if check_item(f"{name} installed", lambda p=package: __import__(p)):
            checks_passed += 1
        else:
            checks_failed += 1
    
    # ========================================================================
    # 2. Environment Variables
    # ========================================================================
    check_section("2. Environment Variables")
    
    # Check .env exists
    env_file = project_root / ".env"
    if check_item(".env file exists", lambda: env_file.exists()):
        checks_passed += 1
    else:
        checks_failed += 1
        print("       Create .env from env.example.txt")
    
    # Check LLM provider
    llm_provider = os.getenv("LLM_PROVIDER", "claude")
    print(f"  [INFO] LLM Provider: {llm_provider}")
    
    # Check API keys based on provider
    if llm_provider == "claude":
        if check_item("ANTHROPIC_API_KEY set", lambda: bool(os.getenv("ANTHROPIC_API_KEY"))):
            checks_passed += 1
        else:
            checks_failed += 1
    elif llm_provider == "openai":
        if check_item("OPENAI_API_KEY set", lambda: bool(os.getenv("OPENAI_API_KEY"))):
            checks_passed += 1
        else:
            checks_failed += 1
    elif llm_provider == "azure":
        if check_item("AZURE_OPENAI_API_KEY set", lambda: bool(os.getenv("AZURE_OPENAI_API_KEY"))):
            checks_passed += 1
        else:
            checks_failed += 1
        if check_item("AZURE_OPENAI_ENDPOINT set", lambda: bool(os.getenv("AZURE_OPENAI_ENDPOINT"))):
            checks_passed += 1
        else:
            checks_failed += 1
    
    # ========================================================================
    # 3. Database Connections
    # ========================================================================
    check_section("3. Database Connections")
    
    # Test Neo4j
    def test_neo4j():
        from neo4j import GraphDatabase
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        username = os.getenv("NEO4J_USERNAME", "neo4j")
        password = os.getenv("NEO4J_PASSWORD")
        
        if not password:
            return False
        
        driver = GraphDatabase.driver(uri, auth=(username, password))
        driver.verify_connectivity()
        driver.close()
        return True
    
    if check_item("Neo4j connection", test_neo4j):
        checks_passed += 1
    else:
        checks_warned += 1
        print("       Make sure Neo4j is running and credentials are correct")
    
    # Test PostgreSQL
    def test_postgres():
        import psycopg2
        host = os.getenv("PGVECTOR_HOST", "localhost")
        port = os.getenv("PGVECTOR_PORT", "5432")
        database = os.getenv("PGVECTOR_DATABASE", "document_analysis")
        user = os.getenv("PGVECTOR_USERNAME", "postgres")
        password = os.getenv("PGVECTOR_PASSWORD")
        
        if not password:
            return False
        
        conn = psycopg2.connect(
            host=host,
            port=port,
            database=database,
            user=user,
            password=password
        )
        conn.close()
        return True
    
    if check_item("PostgreSQL connection", test_postgres):
        checks_passed += 1
    else:
        checks_warned += 1
        print("       Make sure PostgreSQL is running and credentials are correct")
    
    # ========================================================================
    # 4. Configuration Files
    # ========================================================================
    check_section("4. Configuration Files")
    
    config_files = [
        "config/default.yaml",
        "config.yaml",
    ]
    
    for config_file in config_files:
        config_path = project_root / config_file
        if check_item(f"{config_file} exists", lambda p=config_path: p.exists()):
            checks_passed += 1
        else:
            if config_file == "config.yaml":
                checks_warned += 1
            else:
                checks_failed += 1
    
    # ========================================================================
    # 5. Source Directory
    # ========================================================================
    check_section("5. Test Documents")
    
    # Check if test corpus exists
    test_corpus = project_root / "test_corpus"
    if check_item("test_corpus/ directory exists", lambda: test_corpus.exists()):
        checks_passed += 1
        
        # Count files
        if test_corpus.exists():
            files = list(test_corpus.rglob("*.*"))
            print(f"       Found {len(files)} files")
    else:
        checks_warned += 1
        print("       Create test_corpus/ and add 5-10 test documents")
    
    # Check if production corpus exists
    prod_corpus = Path(r"C:\Users\Gavin\Desktop\sector_prop\sector_prop_artifacts\docs")
    if check_item("Production corpus accessible", lambda: prod_corpus.exists()):
        if prod_corpus.exists():
            files = list(prod_corpus.rglob("*.*"))
            print(f"       Found {len(files)} files")
    else:
        print("       Production corpus will be used later")
    
    # ========================================================================
    # Summary
    # ========================================================================
    print(f"\n{'='*80}")
    print("SUMMARY")
    print(f"{'='*80}")
    print(f"  Passed:  {checks_passed}")
    print(f"  Warnings: {checks_warned}")
    print(f"  Failed:  {checks_failed}")
    print(f"{'='*80}")
    
    if checks_failed == 0 and checks_warned == 0:
        print("\n✓ ALL CHECKS PASSED - Ready to run pipeline!")
        print("\nNext step:")
        print("  python scripts/run_pipeline.py --source test_corpus")
        return 0
    elif checks_failed == 0:
        print(f"\n⚠ CHECKS PASSED WITH {checks_warned} WARNING(S)")
        print("\nYou can proceed, but some features may not work:")
        if checks_warned > 0:
            print("  - Database features require Neo4j and PostgreSQL")
            print("  - Vector search requires PostgreSQL + pgvector")
        print("\nTo proceed anyway:")
        print("  python scripts/run_pipeline.py --source test_corpus")
        return 0
    else:
        print(f"\n✗ {checks_failed} CRITICAL CHECK(S) FAILED")
        print("\nPlease fix the issues above before running the pipeline.")
        print("\nCommon fixes:")
        print("  1. Install missing packages: pip install -r requirements.txt")
        print("  2. Create .env file: copy env.example.txt .env")
        print("  3. Add API key to .env file")
        print("  4. Start databases (Neo4j, PostgreSQL)")
        return 1


if __name__ == "__main__":
    sys.exit(main())

