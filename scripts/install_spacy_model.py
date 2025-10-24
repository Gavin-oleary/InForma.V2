"""
Install spaCy language model
Run this if you want to enable additional entity extraction
"""

import subprocess
import sys

print("Installing spaCy language model (en_core_web_sm)...")
print("This will enable additional entity extraction from document content.")
print()

try:
    # Install the model
    result = subprocess.run(
        [sys.executable, "-m", "spacy", "download", "en_core_web_sm"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        print("✅ spaCy model installed successfully!")
        print()
        print("The document analyzer will now extract additional entities like:")
        print("  - Organizations")
        print("  - Locations")
        print("  - People/Roles")
        print("  - Products")
        print()
        print("Note: The system also extracts domain-specific entities from filenames,")
        print("      which often provides better accuracy for this document corpus.")
    else:
        print("❌ Installation failed:")
        print(result.stderr)
        print()
        print("You can manually install with:")
        print("  python -m spacy download en_core_web_sm")
        
except Exception as e:
    print(f"❌ Error: {e}")
    print()
    print("Please manually install with:")
    print("  python -m spacy download en_core_web_sm")

