#!/usr/bin/env python
"""
Run AI persona testing for character creation flow
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))

# Mock the database dependencies before importing
import unittest.mock
sys.modules['psycopg2'] = unittest.mock.Mock()
sys.modules['dotenv'] = unittest.mock.Mock()
sys.modules['world.db'] = unittest.mock.Mock()

from tests.integration.test_character_creation_personas import CharacterCreationPersonaTester

def main():
    tester = CharacterCreationPersonaTester()
    results = tester.test_all_personas()
    
    print("AI Persona Testing Results:")
    print("=" * 50)
    
    for result in results:
        status = "✅ PASS" if result["success"] else "❌ FAIL"
        print(f"{status} {result['persona']}")
        print(f"   Messages: {result['conversation_length']}, Responses: {result['response_count']}")
        if result["errors"]:
            print(f"   Errors: {len(result['errors'])}")
            for error in result["errors"][:3]:  # Show first 3 errors
                print(f"     - {error}")
        print()

if __name__ == "__main__":
    main()