"""
Rule Structure & Output Pydantic Models

Core data models for rule representation, matching the design specification.
Implements FR2.0, FR3.0, FR5.0, FR7.1, FR7.2 requirements.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any, Union
from pydantic import BaseModel, Field, validator


class ConditionOperator(str, Enum):
    """Comparison operators for rule conditions"""
    GT = ">"
    LT = "<"
    GTE = ">="
    LTE = "<="
    EQ = "=="
    NEQ = "!="
    IN = "in"
    NOT_IN = "not_in"
    CONTAINS = "contains"


class LogicalOperator(str, Enum):
    """Boolean logic operators for combining conditions"""
    AND = "AND"
    OR = "OR"
    NOT = "NOT"


class RuleType(str, Enum):
    """Types of underwriting rules"""
    ELIGIBILITY = "Eligibility"
    PRICING = "Pricing"
    COVERAGE = "Coverage"
    REFERRAL = "Referral"
    UNDERWRITING = "Underwriting"


class ActionType(str, Enum):
    """Possible rule actions"""
    APPROVE = "Approve"
    DECLINE = "Decline"
    REFER = "Refer"
    APPLY_RATE = "Apply_Rate"
    APPLY_SURCHARGE = "Apply_Surcharge"
    APPLY_DISCOUNT = "Apply_Discount"
    REQUIRE_ENDORSEMENT = "Require_Endorsement"


class Condition(BaseModel):
    """
    Individual rule condition with support for nested logic.
    
    Represents IF clauses in underwriting rules.
    """
    field: str = Field(..., description="Field name being evaluated")
    operator: ConditionOperator
    value: Union[str, int, float, bool, List[Any]] = Field(..., description="Comparison value")
    logical_operator: Optional[LogicalOperator] = Field(None, description="How to combine with next condition")
    nested_conditions: Optional[List['Condition']] = Field(None, description="Nested condition groups")
    
    @validator('value')
    def validate_value_type(cls, v, values):
        """Ensure value type is compatible with operator"""
        operator = values.get('operator')
        if operator in [ConditionOperator.IN, ConditionOperator.NOT_IN]:
            if not isinstance(v, list):
                raise ValueError(f"Operator {operator} requires a list value")
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "field": "driver_age",
                "operator": ">=",
                "value": 25,
                "logical_operator": "AND"
            }
        }


# Enable forward references for recursive model
Condition.model_rebuild()


class Action(BaseModel):
    """
    Rule action to execute when conditions are met.
    
    Represents THEN clauses in underwriting rules.
    """
    action_type: ActionType
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Action-specific parameters")
    message: Optional[str] = Field(None, description="Human-readable action description")
    
    class Config:
        json_schema_extra = {
            "example": {
                "action_type": "Refer",
                "parameters": {
                    "reason": "Driver age below minimum threshold",
                    "escalation_level": "Senior Underwriter"
                },
                "message": "Refer to senior underwriter for manual review"
            }
        }


class ComponentScores(BaseModel):
    """
    Detailed confidence score breakdown.
    
    FR7.2: Component-level confidence scores for transparency.
    """
    logic_score: float = Field(
        ..., 
        ge=0.0, 
        le=1.0,
        description="S_Logic: Confidence in operator and Boolean nesting accuracy"
    )
    syntax_score: float = Field(
        ..., 
        ge=0.0, 
        le=1.0,
        description="S_Syntax: Confidence in threshold value extraction"
    )
    trace_score: float = Field(
        ..., 
        ge=0.0, 
        le=1.0,
        description="S_Trace: Source text clarity rating (inverse of ambiguity)"
    )
    
    def calculate_grcs(self) -> float:
        """
        Calculate Global Rule Confidence Score (GRCS).
        
        FR7.1: GRCS = (0.4 × S_Logic) + (0.4 × S_Syntax) + (0.2 × S_Trace)
        
        Returns:
            float: Global confidence score between 0.0 and 1.0
        """
        return (
            0.4 * self.logic_score + 
            0.4 * self.syntax_score + 
            0.2 * self.trace_score
        )


class ApprovalStatus(str, Enum):
    """Rule approval workflow states"""
    PENDING_REVIEW = "Pending Review"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    NEEDS_REVISION = "Needs Revision"


class RuleMetadata(BaseModel):
    """
    Rule metadata including confidence scores and approval tracking.
    
    FR7.1, FR10.1: Confidence scoring and human approval tracking.
    """
    global_confidence_score: float = Field(..., ge=0.0, le=1.0, description="GRCS value")
    approval_status: ApprovalStatus = Field(default=ApprovalStatus.PENDING_REVIEW)
    component_scores: ComponentScores
    created_at: datetime = Field(default_factory=datetime.utcnow)
    approved_by: Optional[str] = Field(None, description="User who approved the rule")
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    model_version: str = Field(default="1.0.0", description="LLM model version used")
    
    @validator('global_confidence_score')
    def validate_grcs_matches_components(cls, v, values):
        """Ensure GRCS matches component score calculation"""
        component_scores = values.get('component_scores')
        if component_scores:
            calculated_grcs = component_scores.calculate_grcs()
            if abs(v - calculated_grcs) > 0.01:  # Allow small floating point difference
                raise ValueError(
                    f"GRCS {v} doesn't match calculated value {calculated_grcs}"
                )
        return v


class Rule(BaseModel):
    """
    Complete rule representation matching the design specification.
    
    Implements the JSON schema defined in the design document.
    FR2.0, FR3.0, FR5.0: Core rule structure with full auditability.
    """
    rule_id: str = Field(..., description="Unique rule identifier, e.g., R_CA_005A")
    line_of_business: str = Field(..., description="Insurance LOB this rule applies to")
    rule_type: RuleType
    conditions: List[Condition] = Field(..., description="IF criteria (nested array)")
    action: Action = Field(..., description="THEN outcome")
    source_text: str = Field(..., description="FR5.0: Exact quote for auditability")
    source_page: Optional[int] = Field(None, description="Page number in source document")
    source_document_id: Optional[str] = Field(None, description="Reference to source document")
    metadata: RuleMetadata
    
    def get_grcs(self) -> float:
        """Convenience method to get GRCS value"""
        return self.metadata.global_confidence_score
    
    def is_high_confidence(self, threshold: float = 0.85) -> bool:
        """
        Check if rule meets confidence threshold.
        
        FR7.3: Rules below 85% threshold route to HITL queue.
        
        Args:
            threshold: Minimum confidence score (default: 0.85)
            
        Returns:
            bool: True if GRCS >= threshold
        """
        return self.get_grcs() >= threshold
    
    def needs_human_review(self, threshold: float = 0.85) -> bool:
        """
        Determine if rule requires human review.
        
        Returns:
            bool: True if GRCS < threshold or status is PENDING_REVIEW
        """
        return (
            not self.is_high_confidence(threshold) or 
            self.metadata.approval_status == ApprovalStatus.PENDING_REVIEW
        )
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_id": "R_CA_005A",
                "line_of_business": "Commercial Auto",
                "rule_type": "Eligibility",
                "conditions": [
                    {
                        "field": "driver_age",
                        "operator": ">=",
                        "value": 25,
                        "logical_operator": "AND"
                    },
                    {
                        "field": "liability_limit",
                        "operator": "<=",
                        "value": 500000,
                        "logical_operator": None
                    }
                ],
                "action": {
                    "action_type": "Approve",
                    "parameters": {},
                    "message": "Standard eligibility met"
                },
                "source_text": "Drivers must be at least 25 years old with liability limits not exceeding $500,000.",
                "source_page": 12,
                "metadata": {
                    "global_confidence_score": 0.96,
                    "approval_status": "Approved",
                    "component_scores": {
                        "logic_score": 0.98,
                        "syntax_score": 0.97,
                        "trace_score": 0.90
                    }
                }
            }
        }
