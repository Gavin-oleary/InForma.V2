"""
Configuration Validator
Validates that configuration files are properly formatted and all required settings are present
"""

import sys
from pathlib import Path
import yaml

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def validate_yaml(file_path: Path) -> tuple[bool, list]:
    """Validate YAML file syntax and structure"""
    errors = []
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            
        if not isinstance(config, dict):
            errors.append(f"Root element must be a dictionary, got {type(config)}")
            return False, errors
            
        return True, []
        
    except yaml.YAMLError as e:
        errors.append(f"YAML syntax error: {e}")
        return False, errors
    except FileNotFoundError:
        errors.append(f"File not found: {file_path}")
        return False, errors
    except Exception as e:
        errors.append(f"Unexpected error: {e}")
        return False, errors


def validate_config_structure(config_file: Path) -> tuple[bool, list]:
    """Validate required configuration sections"""
    errors = []
    warnings = []
    
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
        
        # Required top-level sections
        required_sections = ['source', 'llm', 'processing']
        for section in required_sections:
            if section not in config:
                errors.append(f"Missing required section: {section}")
        
        # Validate source configuration
        if 'source' in config:
            if 'directory' not in config['source']:
                errors.append("Missing required: source.directory")
            elif not isinstance(config['source']['directory'], str):
                errors.append("source.directory must be a string")
                
        # Validate LLM configuration
        if 'llm' in config:
            if 'primary_provider' not in config['llm']:
                warnings.append("Missing llm.primary_provider (will default to 'claude')")
            if 'api_keys' not in config['llm']:
                warnings.append("Missing llm.api_keys section")
                
        # Validate processing configuration
        if 'processing' in config:
            if 'batch_size' in config['processing']:
                batch_size = config['processing']['batch_size']
                if not isinstance(batch_size, int) or batch_size < 1:
                    errors.append("processing.batch_size must be a positive integer")
        
        # Check for recommended sections
        recommended = ['neo4j', 'vector_db', 'pipeline']
        for section in recommended:
            if section not in config:
                warnings.append(f"Recommended section missing: {section}")
        
        return len(errors) == 0, errors + warnings
        
    except Exception as e:
        errors.append(f"Error validating structure: {e}")
        return False, errors


def validate_requirements(req_file: Path) -> tuple[bool, list]:
    """Validate requirements.txt"""
    errors = []
    warnings = []
    
    try:
        with open(req_file, 'r', encoding='utf-8') as f:
            lines = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        
        # Check for essential packages
        essential_packages = [
            'anthropic',
            'openai',
            'neo4j',
            'spacy',
            'psycopg2-binary',
            'pyyaml',
            'python-dotenv'
        ]
        
        found_packages = set()
        for line in lines:
            pkg_name = line.split('>=')[0].split('==')[0].strip()
            found_packages.add(pkg_name)
        
        for pkg in essential_packages:
            if pkg not in found_packages:
                errors.append(f"Missing essential package: {pkg}")
        
        if len(lines) == 0:
            errors.append("requirements.txt is empty")
        
        return len(errors) == 0, errors + warnings
        
    except FileNotFoundError:
        errors.append(f"File not found: {req_file}")
        return False, errors
    except Exception as e:
        errors.append(f"Error validating requirements: {e}")
        return False, errors


def main():
    """Run all validation checks"""
    print("=" * 80)
    print("CONFIGURATION VALIDATION")
    print("=" * 80)
    
    project_root = Path(__file__).parent.parent
    all_passed = True
    
    # Validate config files
    print("\n[Config] Validating YAML files...")
    config_files = [
        project_root / 'config' / 'default.yaml',
        project_root / 'config' / 'example.yaml',
        project_root / 'config.yaml',  # Root config
    ]
    
    for config_file in config_files:
        if not config_file.exists():
            print(f"  [SKIP] {config_file.name} (not found)")
            continue
            
        # Syntax validation
        valid, messages = validate_yaml(config_file)
        if valid:
            print(f"  [OK] {config_file.name} - Valid YAML")
        else:
            print(f"  [FAIL] {config_file.name} - Invalid YAML")
            for msg in messages:
                print(f"    - {msg}")
            all_passed = False
            continue
        
        # Structure validation
        valid, messages = validate_config_structure(config_file)
        if valid:
            print(f"  [OK] {config_file.name} - Valid structure")
        else:
            print(f"  [WARN] {config_file.name} - Structure issues")
            all_passed = False
            
        for msg in messages:
            print(f"    - {msg}")
    
    # Validate requirements.txt
    print("\n[Requirements] Validating requirements.txt...")
    req_file = project_root / 'requirements.txt'
    valid, messages = validate_requirements(req_file)
    
    if valid:
        print("  [OK] requirements.txt - All essential packages present")
    else:
        print("  [FAIL] requirements.txt - Missing packages")
        all_passed = False
    
    for msg in messages:
        print(f"    - {msg}")
    
    # Validate .env.example
    print("\n[Environment] Validating .env.example...")
    env_example = project_root / '.env.example'
    if env_example.exists():
        with open(env_example, 'r') as f:
            env_lines = f.readlines()
        
        required_vars = [
            'ANTHROPIC_API_KEY',
            'NEO4J_URI',
            'NEO4J_PASSWORD',
            'PGVECTOR_HOST',
            'PGVECTOR_PASSWORD'
        ]
        
        found_vars = set()
        for line in env_lines:
            if '=' in line and not line.strip().startswith('#'):
                var_name = line.split('=')[0].strip()
                found_vars.add(var_name)
        
        missing = set(required_vars) - found_vars
        if missing:
            print(f"  [WARN] Missing environment variables: {', '.join(missing)}")
        else:
            print("  [OK] All required environment variables documented")
    else:
        print("  [FAIL] .env.example not found")
        all_passed = False
    
    # Summary
    print("\n" + "=" * 80)
    if all_passed:
        print("[SUCCESS] All validations passed!")
        print("=" * 80)
        print("\nNext steps:")
        print("1. Copy .env.example to .env and add your API keys")
        print("2. Update config/default.yaml with your document directory")
        print("3. Run: python scripts/run_pipeline.py --source /path/to/docs")
        return 0
    else:
        print("[FAILED] Some validations failed. Please fix errors above.")
        print("=" * 80)
        return 1


if __name__ == "__main__":
    sys.exit(main())

