"""
Unit Tests for Rule Models

Tests Pydantic models and GRCS calculation.
"""

import pytest
from datetime import datetime
from cognirule.models.rule_models import (
    Condition,
    Action,
    ComponentScores,
    RuleMetadata,
    Rule,
    ConditionOperator,
    ActionType,
    RuleType,
    ApprovalStatus,
)


class TestComponentScores:
    """Test GRCS calculation per FR7.1 formula"""
    
    def test_grcs_calculation_exact_formula(self):
        """Verify GRCS formula: (0.4 × S_Logic) + (0.4 × S_Syntax) + (0.2 × S_Trace)"""
        scores = ComponentScores(
            logic_score=0.98,
            syntax_score=0.97,
            trace_score=0.90
        )
        
        grcs = scores.calculate_grcs()
        expected = (0.4 * 0.98) + (0.4 * 0.97) + (0.2 * 0.90)
        
        assert abs(grcs - expected) < 0.001
        assert abs(grcs - 0.96) < 0.001
    
    def test_grcs_minimum_score(self):
        """Test GRCS with minimum component scores"""
        scores = ComponentScores(
            logic_score=0.0,
            syntax_score=0.0,
            trace_score=0.0
        )
        
        assert scores.calculate_grcs() == 0.0
    
    def test_grcs_maximum_score(self):
        """Test GRCS with maximum component scores"""
        scores = ComponentScores(
            logic_score=1.0,
            syntax_score=1.0,
            trace_score=1.0
        )
        
        assert scores.calculate_grcs() == 1.0
    
    def test_grcs_weighted_correctly(self):
        """Verify Logic and Syntax weighted more than Trace"""
        # High Logic/Syntax, low Trace
        scores1 = ComponentScores(
            logic_score=1.0,
            syntax_score=1.0,
            trace_score=0.0
        )
        
        # High Trace, low Logic/Syntax
        scores2 = ComponentScores(
            logic_score=0.0,
            syntax_score=0.0,
            trace_score=1.0
        )
        
        # Logic/Syntax should contribute more
        assert scores1.calculate_grcs() > scores2.calculate_grcs()
        assert scores1.calculate_grcs() == 0.8  # (0.4 + 0.4 + 0)
        assert scores2.calculate_grcs() == 0.2  # (0 + 0 + 0.2)


class TestCondition:
    """Test Condition model"""
    
    def test_simple_condition(self):
        """Test basic condition creation"""
        cond = Condition(
            field="driver_age",
            operator=ConditionOperator.GTE,
            value=25
        )
        
        assert cond.field == "driver_age"
        assert cond.operator == ">="
        assert cond.value == 25
    
    def test_nested_conditions(self):
        """Test nested condition logic"""
        parent = Condition(
            field="driver_age",
            operator=ConditionOperator.GTE,
            value=25,
            nested_conditions=[
                Condition(
                    field="years_experience",
                    operator=ConditionOperator.GTE,
                    value=5
                )
            ]
        )
        
        assert len(parent.nested_conditions) == 1
        assert parent.nested_conditions[0].field == "years_experience"
    
    def test_in_operator_validation(self):
        """Test IN operator requires list value"""
        # Should work with list
        cond = Condition(
            field="state",
            operator=ConditionOperator.IN,
            value=["CA", "NY", "TX"]
        )
        assert cond.value == ["CA", "NY", "TX"]
        
        # Should fail with non-list
        with pytest.raises(ValueError, match="requires a list value"):
            Condition(
                field="state",
                operator=ConditionOperator.IN,
                value="CA"
            )


class TestRule:
    """Test complete Rule model"""
    
    def create_sample_rule(self, grcs: float = 0.96) -> Rule:
        """Helper to create a sample rule"""
        component_scores = ComponentScores(
            logic_score=0.98,
            syntax_score=0.97,
            trace_score=0.90
        )
        
        # Ensure GRCS matches
        calculated = component_scores.calculate_grcs()
        if abs(calculated - grcs) > 0.01:
            # Adjust trace score to match desired GRCS
            # grcs = 0.4*logic + 0.4*syntax + 0.2*trace
            # trace = (grcs - 0.4*logic - 0.4*syntax) / 0.2
            trace = (grcs - 0.4 * component_scores.logic_score - 0.4 * component_scores.syntax_score) / 0.2
            trace = max(0.0, min(1.0, trace))  # Clamp to [0, 1]
            component_scores = ComponentScores(
                logic_score=component_scores.logic_score,
                syntax_score=component_scores.syntax_score,
                trace_score=trace
            )
        
        metadata = RuleMetadata(
            global_confidence_score=grcs,
            approval_status=ApprovalStatus.PENDING_REVIEW,
            component_scores=component_scores,
        )
        
        return Rule(
            rule_id="R_TEST_001",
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
                message="Standard eligibility met"
            ),
            source_text="Drivers must be at least 25 years old.",
            metadata=metadata,
        )
    
    def test_rule_creation(self):
        """Test basic rule creation"""
        rule = self.create_sample_rule()
        
        assert rule.rule_id == "R_TEST_001"
        assert rule.line_of_business == "Commercial Auto"
        assert len(rule.conditions) == 1
    
    def test_get_grcs(self):
        """Test GRCS retrieval method"""
        rule = self.create_sample_rule(grcs=0.96)
        
        assert abs(rule.get_grcs() - 0.96) < 0.01
    
    def test_is_high_confidence(self):
        """Test confidence threshold checking"""
        # High confidence rule
        high_rule = self.create_sample_rule(grcs=0.95)
        assert high_rule.is_high_confidence(threshold=0.85)
        assert high_rule.is_high_confidence(threshold=0.90)
        
        # Low confidence rule
        low_rule = self.create_sample_rule(grcs=0.75)
        assert not low_rule.is_high_confidence(threshold=0.85)
    
    def test_needs_human_review(self):
        """Test HITL requirement detection"""
        # Low confidence - needs review
        low_rule = self.create_sample_rule(grcs=0.70)
        assert low_rule.needs_human_review(threshold=0.85)
        
        # High confidence but pending - still needs review
        high_rule = self.create_sample_rule(grcs=0.95)
        high_rule.metadata.approval_status = ApprovalStatus.PENDING_REVIEW
        assert high_rule.needs_human_review(threshold=0.85)
        
        # High confidence and approved - no review needed
        high_rule.metadata.approval_status = ApprovalStatus.APPROVED
        assert not high_rule.needs_human_review(threshold=0.85)
    
    def test_grcs_matches_component_calculation(self):
        """Test metadata validator ensures GRCS matches components"""
        component_scores = ComponentScores(
            logic_score=0.98,
            syntax_score=0.97,
            trace_score=0.90
        )
        
        calculated_grcs = component_scores.calculate_grcs()
        
        # Should succeed with matching GRCS
        metadata = RuleMetadata(
            global_confidence_score=calculated_grcs,
            approval_status=ApprovalStatus.PENDING_REVIEW,
            component_scores=component_scores,
        )
        
        assert metadata.global_confidence_score == calculated_grcs
        
        # Should fail with mismatched GRCS
        with pytest.raises(ValueError, match="doesn't match calculated value"):
            RuleMetadata(
                global_confidence_score=0.50,  # Wrong!
                approval_status=ApprovalStatus.PENDING_REVIEW,
                component_scores=component_scores,
            )


class TestAction:
    """Test Action model"""
    
    def test_approve_action(self):
        """Test approval action"""
        action = Action(
            action_type=ActionType.APPROVE,
            parameters={},
            message="Standard eligibility met"
        )
        
        assert action.action_type == ActionType.APPROVE
        assert action.message == "Standard eligibility met"
    
    def test_refer_action_with_parameters(self):
        """Test referral action with parameters"""
        action = Action(
            action_type=ActionType.REFER,
            parameters={
                "reason": "High risk factors",
                "escalation_level": "Senior Underwriter"
            },
            message="Refer for manual review"
        )
        
        assert action.action_type == ActionType.REFER
        assert action.parameters["reason"] == "High risk factors"
        assert action.parameters["escalation_level"] == "Senior Underwriter"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
