"""
Neo4j Connection Diagnostics
Helps diagnose and fix Neo4j connection issues
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment
load_dotenv()

print("="*80)
print("NEO4J CONNECTION DIAGNOSTICS")
print("="*80)
print()

# Step 1: Check if Neo4j is running
print("Step 1: Checking if Neo4j is accessible...")
print("-"*80)

import socket

def check_port(host, port):
    """Check if a port is open"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex((host, port))
        sock.close()
        return result == 0
    except:
        return False

if check_port('localhost', 7687):
    print("✓ Neo4j Bolt port (7687) is OPEN")
    print("  Neo4j service is running!")
else:
    print("✗ Neo4j Bolt port (7687) is CLOSED")
    print("  Neo4j service is NOT running or not accessible")
    print()
    print("Solutions:")
    print("  1. Start Neo4j Desktop and click 'Start' on your database")
    print("  2. Or start Neo4j service:")
    print("     Windows: services.msc -> Neo4j -> Start")
    print("     Linux: sudo systemctl start neo4j")
    print("     Mac: neo4j start")
    sys.exit(1)

print()

# Step 2: Check environment variables
print("Step 2: Checking environment variables...")
print("-"*80)

uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
username = os.getenv("NEO4J_USERNAME", "neo4j")
password = os.getenv("NEO4J_PASSWORD")
database = os.getenv("NEO4J_DATABASE", "neo4j")

print(f"NEO4J_URI: {uri}")
print(f"NEO4J_USERNAME: {username}")
print(f"NEO4J_PASSWORD: {'*' * len(password) if password else '(NOT SET)'}")
print(f"NEO4J_DATABASE: {database}")
print()

if not password or password == "your_password" or password == "your_neo4j_password":
    print("✗ NEO4J_PASSWORD is not set or using placeholder")
    print()
    print("You need to set your actual Neo4j password!")
    print()
    print("Where to find it:")
    print("  1. Open Neo4j Desktop")
    print("  2. Select your database")
    print("  3. Click '...' (three dots) -> 'Open folder' -> 'Configuration'")
    print("  4. Look for password in dbms settings")
    print()
    print("Or reset password:")
    print("  1. Open Neo4j Desktop")
    print("  2. Stop the database")
    print("  3. Click '...' -> 'Administration' -> 'Set password'")
    print("  4. Set a new password (remember it!)")
    print()
    
    # Interactive password input
    import getpass
    print("Would you like to test with a different password? (won't save to .env)")
    test_password = getpass.getpass("Enter Neo4j password to test (or press Enter to skip): ")
    
    if test_password:
        password = test_password
    else:
        print("\nSkipping connection test.")
        sys.exit(1)

print()

# Step 3: Test connection with different auth methods
print("Step 3: Testing connection...")
print("-"*80)

try:
    from neo4j import GraphDatabase
    
    # Test 1: Basic authentication
    print(f"Attempting connection to {uri}...")
    print(f"Username: {username}")
    print(f"Password: {'*' * len(password)}")
    print()
    
    driver = GraphDatabase.driver(uri, auth=(username, password))
    
    # Verify connectivity
    driver.verify_connectivity()
    
    print("✓ CONNECTION SUCCESSFUL!")
    print()
    
    # Get server info
    with driver.session(database=database) as session:
        result = session.run("CALL dbms.components() YIELD name, versions, edition")
        for record in result:
            print(f"  Neo4j {record['name']}: {record['versions'][0]} ({record['edition']})")
    
    # Test query
    with driver.session(database=database) as session:
        result = session.run("MATCH (n) RETURN count(n) as count")
        count = result.single()["count"]
        print(f"  Database '{database}': {count} nodes")
    
    driver.close()
    
    print()
    print("="*80)
    print("SUCCESS!")
    print("="*80)
    print()
    print("Your Neo4j connection is working!")
    print()
    
    if os.getenv("NEO4J_PASSWORD") != password:
        print("⚠ Password tested successfully but NOT saved to .env")
        print()
        print("To save this password:")
        print("  1. Open .env file")
        print("  2. Update NEO4J_PASSWORD=<your_password>")
        print(f"  3. Save the file")
    else:
        print("✓ Password in .env file is correct!")
    
    print()
    print("Next step:")
    print("  python scripts/check_prerequisites.py")
    
except Exception as e:
    print("✗ CONNECTION FAILED")
    print()
    print(f"Error: {e}")
    print()
    print("="*80)
    print("TROUBLESHOOTING")
    print("="*80)
    print()
    
    error_str = str(e).lower()
    
    if "unauthorized" in error_str or "authentication" in error_str:
        print("Issue: Wrong password")
        print()
        print("Solutions:")
        print("  1. Check password in Neo4j Desktop:")
        print("     - Open Neo4j Desktop")
        print("     - Click on your database")
        print("     - Look for password in connection details")
        print()
        print("  2. Reset password:")
        print("     - Stop the database in Neo4j Desktop")
        print("     - Click '...' -> 'Administration' -> 'Set password'")
        print("     - Set a new password")
        print("     - Start the database")
        print("     - Update NEO4J_PASSWORD in .env file")
        print()
        print("  3. Default password might be:")
        print("     - 'neo4j' (if first time setup)")
        print("     - Check Neo4j Desktop for the password it shows")
        
    elif "refused" in error_str or "failed to establish" in error_str:
        print("Issue: Cannot connect to Neo4j")
        print()
        print("Solutions:")
        print("  1. Start Neo4j:")
        print("     - Open Neo4j Desktop")
        print("     - Click 'Start' on your database")
        print()
        print("  2. Check if port 7687 is correct:")
        print("     - Neo4j Desktop shows the bolt:// URL")
        print("     - Update NEO4J_URI in .env if different")
        
    elif "database" in error_str:
        print("Issue: Database doesn't exist")
        print()
        print("Solutions:")
        print("  1. Check database name:")
        print("     - Default is 'neo4j'")
        print("     - Update NEO4J_DATABASE in .env")
    
    else:
        print("Issue: Unknown error")
        print()
        print("Common solutions:")
        print("  1. Restart Neo4j Desktop")
        print("  2. Check Neo4j logs in Neo4j Desktop")
        print("  3. Try creating a new database in Neo4j Desktop")
    
    sys.exit(1)

