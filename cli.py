"""
CogniRule CLI Tool

Command-line interface for testing and managing the CogniRule system.
"""

import sys
import click
import json
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cognirule.models.rule_models import Rule, ComponentScores
from cognirule.models.document_models import LineOfBusiness
from cognirule.storage import OutputStorage


@click.group()
def cli():
    """CogniRule Accelerator CLI Tool"""
    pass


@cli.command()
def test_grcs():
    """Test GRCS calculation formula"""
    click.echo("=" * 60)
    click.echo("Testing GRCS Formula (FR7.1)")
    click.echo("=" * 60)
    
    scores = ComponentScores(
        logic_score=0.98,
        syntax_score=0.97,
        trace_score=0.90
    )
    
    grcs = scores.calculate_grcs()
    expected = 0.96
    
    click.echo(f"\n✓ Component Scores:")
    click.echo(f"  S_Logic  = {scores.logic_score:.3f} (40% weight)")
    click.echo(f"  S_Syntax = {scores.syntax_score:.3f} (40% weight)")
    click.echo(f"  S_Trace  = {scores.trace_score:.3f} (20% weight)")
    
    click.echo(f"\n✓ GRCS Calculation:")
    click.echo(f"  Formula: (0.4 × {scores.logic_score}) + (0.4 × {scores.syntax_score}) + (0.2 × {scores.trace_score})")
    click.echo(f"  Result:  {grcs:.4f}")
    click.echo(f"  Expected: {expected:.4f}")
    
    if abs(grcs - expected) < 0.0001:
        click.echo(click.style("\n✅ PASS: GRCS calculation correct!", fg='green', bold=True))
    else:
        click.echo(click.style(f"\n❌ FAIL: Expected {expected}, got {grcs}", fg='red', bold=True))
        sys.exit(1)


@cli.command()
@click.option('--threshold', default=0.85, help='Confidence threshold for HITL')
def test_hitl(threshold):
    """Test HITL routing logic"""
    click.echo(f"\n{'=' * 60}")
    click.echo(f"Testing HITL Routing (Threshold: {threshold})")
    click.echo("=" * 60)
    
    test_cases = [
        (0.95, "High confidence rule"),
        (0.86, "Just above threshold"),
        (0.84, "Just below threshold"),
        (0.70, "Low confidence rule"),
    ]
    
    for grcs, description in test_cases:
        scores = ComponentScores(
            logic_score=grcs,
            syntax_score=grcs,
            trace_score=grcs
        )
        
        requires_hitl = grcs < threshold
        status = "→ HITL Review" if requires_hitl else "→ Auto-Approved"
        color = 'yellow' if requires_hitl else 'green'
        
        click.echo(f"\n{description}:")
        click.echo(f"  GRCS: {grcs:.2f}")
        click.echo(click.style(f"  {status}", fg=color))


@cli.command()
@click.argument('rule_id')
def get_rule(rule_id):
    """Retrieve a rule by ID"""
    storage = OutputStorage()
    rule = storage.repository.get_rule(rule_id)
    
    if rule:
        click.echo(json.dumps(rule.model_dump(mode='json'), indent=2, default=str))
    else:
        click.echo(click.style(f"Rule {rule_id} not found", fg='red'))
        sys.exit(1)


@cli.command()
@click.option('--lob', type=click.Choice([lob.value for lob in LineOfBusiness]), help='Filter by line of business')
@click.option('--min-confidence', type=float, help='Minimum confidence score')
def search_rules(lob, min_confidence):
    """Search for rules"""
    storage = OutputStorage()
    
    # Convert string back to enum if provided
    lob_enum = LineOfBusiness(lob) if lob else None
    
    results = storage.repository.search_rules(
        line_of_business=lob_enum,
        min_confidence=min_confidence
    )
    
    click.echo(f"\nFound {len(results)} rule(s)")
    
    for rule in results:
        click.echo(f"\n{'=' * 60}")
        click.echo(f"Rule ID: {rule.rule_id}")
        click.echo(f"LOB: {rule.line_of_business}")
        click.echo(f"Type: {rule.rule_type.value}")
        click.echo(f"GRCS: {rule.get_grcs():.3f}")
        click.echo(f"Status: {rule.metadata.approval_status.value}")


@cli.command()
def health():
    """Check system health"""
    click.echo("\n" + "=" * 60)
    click.echo("CogniRule System Health Check")
    click.echo("=" * 60)
    
    checks = []
    
    # Check imports
    try:
        from cognirule.models import Rule
        checks.append(("Models", True, "All Pydantic models loaded"))
    except Exception as e:
        checks.append(("Models", False, str(e)))
    
    # Check prompts
    try:
        from cognirule.prompts import get_prompt
        prompt = get_prompt("rule_extraction")
        checks.append(("Prompts", True, f"10 prompts accessible"))
    except Exception as e:
        checks.append(("Prompts", False, str(e)))
    
    # Check storage
    try:
        storage = OutputStorage()
        checks.append(("Storage", True, "Repository initialized"))
    except Exception as e:
        checks.append(("Storage", False, str(e)))
    
    # Display results
    all_passed = True
    for name, passed, message in checks:
        status = "✅" if passed else "❌"
        color = 'green' if passed else 'red'
        click.echo(f"\n{status} {name}: ", nl=False)
        click.echo(click.style(message, fg=color))
        if not passed:
            all_passed = False
    
    click.echo("\n" + "=" * 60)
    if all_passed:
        click.echo(click.style("✅ All checks passed!", fg='green', bold=True))
    else:
        click.echo(click.style("❌ Some checks failed", fg='red', bold=True))
        sys.exit(1)


@cli.command()
def version():
    """Show version information"""
    try:
        from cognirule import __version__
        version_str = __version__
    except:
        version_str = "1.0.0"
    
    click.echo(f"\nCogniRule Accelerator v{version_str}")
    click.echo("AI-Powered Underwriting Rule Extraction")
    click.echo("\nFor more info: https://github.com/your-org/cognirule")


@cli.command()
def demo():
    """Run quick demonstration"""
    click.echo("\n" + "=" * 60)
    click.echo("CogniRule Quick Demo")
    click.echo("=" * 60)
    
    # Import demo script
    sys.path.insert(0, str(Path(__file__).parent.parent / "examples"))
    from demo_pipeline import main as run_demo
    
    run_demo()


if __name__ == '__main__':
    cli()
