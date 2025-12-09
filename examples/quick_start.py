"""
Quick Start Script

Minimal example to test the system is working.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cognirule.models.rule_models import ComponentScores


def main():
    print("="*60)
    print("CogniRule Accelerator - Quick Start Test")
    print("="*60)
    
    # Test GRCS calculation
    print("\n✓ Testing GRCS Formula (FR7.1):")
    print("  Formula: (0.4 × S_Logic) + (0.4 × S_Syntax) + (0.2 × S_Trace)")
    
    scores = ComponentScores(
        logic_score=0.98,
        syntax_score=0.97,
        trace_score=0.90
    )
    
    grcs = scores.calculate_grcs()
    
    print(f"\n  Input Scores:")
    print(f"    S_Logic  = {scores.logic_score}")
    print(f"    S_Syntax = {scores.syntax_score}")
    print(f"    S_Trace  = {scores.trace_score}")
    
    print(f"\n  Calculated GRCS = {grcs:.4f}")
    print(f"  Expected GRCS   = 0.9600")
    
    if abs(grcs - 0.96) < 0.0001:
        print("\n✅ GRCS calculation CORRECT!")
    else:
        print(f"\n❌ GRCS calculation FAILED! Got {grcs}, expected 0.96")
        return 1
    
    print("\n" + "="*60)
    print("✅ System is working correctly!")
    print("="*60)
    print("\nNext steps:")
    print("1. Run full demo: python examples/demo_pipeline.py")
    print("2. Run tests: pytest tests/ -v")
    print("3. Start API: docker-compose up -d")
    print("="*60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
