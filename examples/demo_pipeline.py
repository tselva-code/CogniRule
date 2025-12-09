"""
Example Script: Document Processing Pipeline

Demonstrates end-to-end document processing without requiring LLM API.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cognirule.models.document_models import (
    DocumentMetadata,
    DocumentIngestionRequest,
    DocumentFormat,
    LineOfBusiness,
    ProcessedDocument,
)
from cognirule.models.rule_models import (
    Rule,
    Condition,
    Action,
    ComponentScores,
    RuleMetadata,
    ConditionOperator,
    ActionType,
    RuleType,
    ApprovalStatus,
)
from cognirule.ingestion import DocumentIngestion
from cognirule.storage import OutputStorage


def create_sample_rule() -> Rule:
    """Create a sample rule for demonstration"""
    
    # Define conditions
    conditions = [
        Condition(
            field="driver_age",
            operator=ConditionOperator.GTE,
            value=25,
            logical_operator=None
        ),
        Condition(
            field="years_licensed",
            operator=ConditionOperator.GTE,
            value=3,
            logical_operator=None
        )
    ]
    
    # Define action
    action = Action(
        action_type=ActionType.APPROVE,
        parameters={
            "underwriting_tier": "Standard",
            "rate_class": "Preferred"
        },
        message="Meets minimum driver qualifications"
    )
    
    # Calculate component scores
    component_scores = ComponentScores(
        logic_score=0.98,
        syntax_score=0.95,
        trace_score=0.92
    )
    
    grcs = component_scores.calculate_grcs()
    print(f"✓ Calculated GRCS: {grcs:.3f}")
    print(f"  - Logic Score:  {component_scores.logic_score:.3f} (weight: 40%)")
    print(f"  - Syntax Score: {component_scores.syntax_score:.3f} (weight: 40%)")
    print(f"  - Trace Score:  {component_scores.trace_score:.3f} (weight: 20%)")
    
    # Create metadata
    metadata = RuleMetadata(
        global_confidence_score=grcs,
        approval_status=ApprovalStatus.APPROVED,
        component_scores=component_scores,
    )
    
    # Create complete rule
    rule = Rule(
        rule_id="R_CA_EXAMPLE_001",
        line_of_business="Commercial Auto",
        rule_type=RuleType.ELIGIBILITY,
        conditions=conditions,
        action=action,
        source_text=(
            "Drivers must be at least 25 years of age and must have been "
            "licensed for a minimum of 3 years to qualify for standard coverage."
        ),
        source_page=12,
        source_document_id="DOC_EXAMPLE_001",
        metadata=metadata,
    )
    
    return rule


def demonstrate_confidence_threshold():
    """Demonstrate HITL routing based on confidence"""
    
    print("\n" + "="*70)
    print("CONFIDENCE THRESHOLD DEMONSTRATION (FR7.3)")
    print("="*70)
    
    threshold = 0.85
    print(f"\nConfidence Threshold: {threshold}")
    
    # High confidence rule
    high_conf = ComponentScores(
        logic_score=0.98,
        syntax_score=0.95,
        trace_score=0.92
    )
    high_grcs = high_conf.calculate_grcs()
    
    # Low confidence rule
    low_conf = ComponentScores(
        logic_score=0.75,
        syntax_score=0.80,
        trace_score=0.65
    )
    low_grcs = low_conf.calculate_grcs()
    
    print(f"\n✓ High Confidence Rule: GRCS = {high_grcs:.3f}")
    print(f"  → Status: {'Auto-Approved' if high_grcs >= threshold else 'Needs HITL Review'}")
    
    print(f"\n✗ Low Confidence Rule: GRCS = {low_grcs:.3f}")
    print(f"  → Status: {'Auto-Approved' if low_grcs >= threshold else 'Needs HITL Review'}")
    print(f"  → Reason: Low trace score ({low_conf.trace_score:.3f}) indicates source ambiguity")


def demonstrate_rule_storage():
    """Demonstrate rule storage and retrieval"""
    
    print("\n" + "="*70)
    print("RULE STORAGE & RETRIEVAL")
    print("="*70)
    
    # Create storage
    storage = OutputStorage()
    
    # Create and store a rule
    rule = create_sample_rule()
    
    print(f"\n✓ Storing rule: {rule.rule_id}")
    storage.store_rule(rule, user_id="system_demo")
    
    # Retrieve rule
    retrieved = storage.repository.get_rule(rule.rule_id)
    
    if retrieved:
        print(f"✓ Retrieved rule: {retrieved.rule_id}")
        print(f"  - Line of Business: {retrieved.line_of_business}")
        print(f"  - Rule Type: {retrieved.rule_type.value}")
        print(f"  - Conditions: {len(retrieved.conditions)}")
        print(f"  - GRCS: {retrieved.get_grcs():.3f}")
        print(f"  - Approval Status: {retrieved.metadata.approval_status.value}")
    
    # Search rules
    print(f"\n✓ Searching for Commercial Auto rules...")
    results = storage.repository.search_rules(
        line_of_business=LineOfBusiness.COMMERCIAL_AUTO,
        min_confidence=0.90
    )
    print(f"  Found {len(results)} rule(s) matching criteria")


def demonstrate_rule_json_export():
    """Demonstrate rule JSON export"""
    
    print("\n" + "="*70)
    print("RULE JSON EXPORT (FR3.0)")
    print("="*70)
    
    rule = create_sample_rule()
    
    # Export to JSON
    import json
    rule_json = rule.model_dump(mode='json')
    
    print("\n✓ Exported Rule as JSON:")
    print(json.dumps(rule_json, indent=2, default=str)[:500] + "...")


def main():
    """Run all demonstrations"""
    
    print("\n" + "="*70)
    print("COGNIRULE ACCELERATOR - DEMONSTRATION")
    print("="*70)
    
    print("\n" + "="*70)
    print("SAMPLE RULE CREATION")
    print("="*70)
    
    rule = create_sample_rule()
    
    print(f"\n✓ Created Rule: {rule.rule_id}")
    print(f"  - Line of Business: {rule.line_of_business}")
    print(f"  - Rule Type: {rule.rule_type.value}")
    print(f"  - Source Text: {rule.source_text[:80]}...")
    print(f"  - Conditions: {len(rule.conditions)}")
    print(f"  - Action: {rule.action.action_type.value}")
    
    print(f"\n✓ Confidence Assessment:")
    print(f"  - Requires HITL Review: {rule.needs_human_review()}")
    print(f"  - High Confidence (>= 0.85): {rule.is_high_confidence()}")
    
    # Run other demonstrations
    demonstrate_confidence_threshold()
    demonstrate_rule_storage()
    demonstrate_rule_json_export()
    
    print("\n" + "="*70)
    print("DEMONSTRATION COMPLETE")
    print("="*70)
    print("\nNext Steps:")
    print("1. Add OPENAI_API_KEY to .env file")
    print("2. Run: docker-compose up -d")
    print("3. Upload a real underwriting guide via API")
    print("4. Review extracted rules at http://localhost:8000/docs")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()
