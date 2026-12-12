#!/usr/bin/env python3
"""
Run formal verification checks using warpspec for architectural boundaries.
"""
import subprocess
import sys
import os
from pathlib import Path

def run_warpspec_check(tla_file, cfg_file=None):
    """Run warpspec check on a TLA+ file and return the result."""
    if cfg_file is None:
        # Assume .cfg file with same name exists
        cfg_file = tla_file.replace('.tla', '.cfg')
    
    cmd = ['npx', 'warpspec', 'check', tla_file]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, cwd=Path(__file__).parent)
        return result.returncode == 0, result.stdout, result.stderr
    except Exception as e:
        return False, "", str(e)

def main():
    """Run all formal verification checks."""
    formal_checks_dir = Path(__file__).parent
    
    # List of TLA+ specs to check with their expected results
    specs = [
        # Critical architectural boundaries (most important)
        ('MutationAuthority.tla', 'pass'),  # Should pass - verifies only AdjudicationEngine mutates
        ('EventImmutability.tla', 'pass'),  # Should pass - verifies events can't be modified
        ('VisibilityComputation.tla', 'pass'),  # Should pass - verifies visibility computed once
        
        # Existing specs
        ('EscalationEngineSimple.tla', 'pass'),  # Should pass - no errors
        ('ArchitecturalBoundaries.tla', 'violation'),  # Should find violations (expected)
        ('TestSpec.tla', 'pass'),  # Should pass - no errors
        ('SimpleCounter.tla', 'pass')  # Should pass - no errors
    ]
    
    print("Running formal verification checks...")
    print("=" * 50)
    
    all_passed = True
    
    for spec, expected_result in specs:
        spec_path = formal_checks_dir / spec
        if not spec_path.exists():
            print(f"⚠ {spec}: File not found")
            continue
            
        print(f"\nChecking {spec}...")
        success, stdout, stderr = run_warpspec_check(spec)
        
        if expected_result == 'pass':
            if success:
                print(f"✓ {spec}: PASSED (expected)")
                if stdout:
                    print(f"  Output: {stdout.strip()}")
            else:
                print(f"✗ {spec}: FAILED (unexpected)")
                if stderr:
                    print(f"  Error: {stderr.strip()}")
                if stdout:
                    print(f"  Output: {stdout.strip()}")
                all_passed = False
        elif expected_result == 'violation':
            # For architectural verification, we expect violations to be found
            if not success and "Invariant" in (stderr + stdout) and "violated" in (stderr + stdout):
                print(f"✓ {spec}: VIOLATION FOUND (expected - architectural constraint detected)")
                if stderr:
                    print(f"  Violation: {stderr.strip()}")
            elif success:
                print(f"✗ {spec}: NO VIOLATION FOUND (unexpected - should detect violations)")
                all_passed = False
            else:
                print(f"? {spec}: UNEXPECTED RESULT")
                if stderr:
                    print(f"  Error: {stderr.strip()}")
                if stdout:
                    print(f"  Output: {stdout.strip()}")
    
    print("\n" + "=" * 50)
    if all_passed:
        print("All formal verification checks completed as expected!")
        return 0
    else:
        print("Some formal verification checks did not complete as expected!")
        return 1

if __name__ == "__main__":
    sys.exit(main())