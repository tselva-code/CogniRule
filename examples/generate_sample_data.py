"""
Sample Data Generator

Creates sample rules and test data for development and testing.
"""

import sys
import json
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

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
from cognirule.storage import OutputStorage


def create_driver_age_rule():
    """Sample rule: Minimum driver age requirement"""
    scores = ComponentScores(
        logic_score=0.98,
        syntax_score=0.97,
        trace_score=0.92
    )
    
    return Rule(
        rule_id="R_CA_001",
        line_of_business="Commercial Auto",
        rule_type=RuleType.ELIGIBILITY,
        conditions=[
            Condition(
                field="driver_age",
                operator=ConditionOperator.GTE,
                value=25
            )
        ],
        action=Action(
            action_type=ActionType.APPROVE,
            parameters={},
            message="Meets minimum age requirement"
        ),
        source_text="Drivers must be at least 25 years of age",
        source_page=1,
        metadata=RuleMetadata(
            global_confidence_score=scores.calculate_grcs(),
            component_scores=scores,
            approval_status=ApprovalStatus.APPROVED
        )
    )


def create_experience_rule():
    """Sample rule: Minimum driving experience"""
    scores = ComponentScores(
        logic_score=0.96,
        syntax_score=0.95,
        trace_score=0.90
    )
    
    return Rule(
        rule_id="R_CA_002",
        line_of_business="Commercial Auto",
        rule_type=RuleType.ELIGIBILITY,
        conditions=[
            Condition(
                field="years_licensed",
                operator=ConditionOperator.GTE,
                value=3
            )
        ],
        action=Action(
            action_type=ActionType.APPROVE,
            parameters={},
            message="Meets minimum experience requirement"
        ),
        source_text="Drivers must have been continuously licensed for a minimum of 3 years",
        source_page=1,
        metadata=RuleMetadata(
            global_confidence_score=scores.calculate_grcs(),
            component_scores=scores,
            approval_status=ApprovalStatus.APPROVED
        )
    )


def create_violations_referral_rule():
    """Sample rule: Multiple violations require referral"""
    scores = ComponentScores(
        logic_score=0.88,
        syntax_score=0.90,
        trace_score=0.75
    )
    
    return Rule(
        rule_id="R_CA_003",
        line_of_business="Commercial Auto",
        rule_type=RuleType.REFERRAL,
        conditions=[
            Condition(
                field="moving_violations_3yr",
                operator=ConditionOperator.GTE,
                value=3
            ),
            Condition(
                field="moving_violations_3yr",
                operator=ConditionOperator.LTE,
                value=4
            )
        ],
        action=Action(
            action_type=ActionType.REFER,
            parameters={
                "reason": "Multiple violations",
                "escalation_level": "Senior Underwriter"
            },
            message="Refer to senior underwriter for manual review"
        ),
        source_text="If the driver has more than 2 moving violations but fewer than 4, refer to senior underwriter",
        source_page=1,
        metadata=RuleMetadata(
            global_confidence_score=scores.calculate_grcs(),
            component_scores=scores,
            approval_status=ApprovalStatus.PENDING_REVIEW  # Low confidence
        )
    )


def create_dui_decline_rule():
    """Sample rule: DUI results in decline"""
    scores = ComponentScores(
        logic_score=0.99,
        syntax_score=0.98,
        trace_score=0.95
    )
    
    return Rule(
        rule_id="R_CA_004",
        line_of_business="Commercial Auto",
        rule_type=RuleType.ELIGIBILITY,
        conditions=[
            Condition(
                field="dui_convictions_5yr",
                operator=ConditionOperator.GT,
                value=0
            )
        ],
        action=Action(
            action_type=ActionType.DECLINE,
            parameters={
                "reason": "DUI conviction within 5 years"
            },
            message="Coverage must be declined"
        ),
        source_text="Coverage must be declined for any driver with DUI/DWI conviction in past 5 years",
        source_page=5,
        metadata=RuleMetadata(
            global_confidence_score=scores.calculate_grcs(),
            component_scores=scores,
            approval_status=ApprovalStatus.APPROVED
        )
    )


def create_liability_limit_rule():
    """Sample rule: Minimum liability coverage"""
    scores = ComponentScores(
        logic_score=0.95,
        syntax_score=0.97,
        trace_score=0.88
    )
    
    return Rule(
        rule_id="R_CA_005",
        line_of_business="Commercial Auto",
        rule_type=RuleType.COVERAGE,
        conditions=[
            Condition(
                field="bodily_injury_per_person",
                operator=ConditionOperator.GTE,
                value=100000
            ),
            Condition(
                field="bodily_injury_per_accident",
                operator=ConditionOperator.GTE,
                value=300000
            ),
            Condition(
                field="property_damage",
                operator=ConditionOperator.GTE,
                value=50000
            )
        ],
        action=Action(
            action_type=ActionType.APPROVE,
            parameters={},
            message="Meets minimum liability requirements"
        ),
        source_text="Minimum bodily injury: $100,000 per person / $300,000 per accident. Minimum property damage: $50,000",
        source_page=3,
        metadata=RuleMetadata(
            global_confidence_score=scores.calculate_grcs(),
            component_scores=scores,
            approval_status=ApprovalStatus.APPROVED
        )
    )


def generate_sample_data(output_file: str = None):
    """Generate all sample rules and optionally save to file"""
    
    rules = [
        create_driver_age_rule(),
        create_experience_rule(),
        create_violations_referral_rule(),
        create_dui_decline_rule(),
        create_liability_limit_rule(),
    ]
    
    print(f"\nGenerated {len(rules)} sample rules:")
    for rule in rules:
        needs_review = "⚠️  HITL Required" if rule.needs_human_review() else "✅ Auto-Approved"
        print(f"  {rule.rule_id}: {rule.rule_type.value} (GRCS: {rule.get_grcs():.3f}) - {needs_review}")
    
    # Save to storage
    storage = OutputStorage()
    for rule in rules:
        storage.store_rule(rule, user_id="sample_data_generator")
    
    print(f"\n✓ Stored {len(rules)} rules in repository")
    
    # Optionally export to JSON
    if output_file:
        data = {
            "generated_at": datetime.utcnow().isoformat(),
            "rule_count": len(rules),
            "rules": [rule.model_dump(mode='json') for rule in rules]
        }
        
        with open(output_file, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"✓ Exported to {output_file}")
    
    return rules


if __name__ == "__main__":
    import sys
    
    output_file = sys.argv[1] if len(sys.argv) > 1 else None
    rules = generate_sample_data(output_file)
    
    print("\n" + "=" * 60)
    print("Sample data generation complete!")
    print("=" * 60)
