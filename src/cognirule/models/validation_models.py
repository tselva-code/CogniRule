"""
Validation & Governance Pydantic Models

Models for Human-in-the-Loop (HITL) workflows, approval tracking, 
and bias detection.

Implements FR7.3, FR8.3, FR10.1, FR10.2 requirements.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from .rule_models import Rule, ApprovalStatus


class ReviewPriority(str, Enum):
    """Priority levels for human review queue"""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"


class ReviewQueueItem(BaseModel):
    """
    Rule pending human review in the HITL queue.
    
    FR7.3: Rules with GRCS < 85% automatically routed here.
    """
    queue_item_id: str
    rule: Rule
    reason: str = Field(..., description="Why this rule requires review")
    priority: ReviewPriority = Field(default=ReviewPriority.MEDIUM)
    queued_at: datetime = Field(default_factory=datetime.utcnow)
    assigned_to: Optional[str] = Field(None, description="Underwriter assigned to review")
    assigned_at: Optional[datetime] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "queue_item_id": "QUEUE_001",
                "rule": {
                    "rule_id": "R_CA_010B",
                    "line_of_business": "Commercial Auto",
                    "rule_type": "Eligibility",
                    "conditions": [],
                    "action": {},
                    "source_text": "Ambiguous text requiring clarification...",
                    "metadata": {
                        "global_confidence_score": 0.78,
                        "component_scores": {
                            "logic_score": 0.85,
                            "syntax_score": 0.82,
                            "trace_score": 0.60
                        }
                    }
                },
                "reason": "Low trace confidence (0.60) - source text ambiguous",
                "priority": "High"
            }
        }


class ApprovalDecision(str, Enum):
    """Human approval decision options"""
    APPROVE = "Approve"
    REJECT = "Reject"
    REQUEST_REVISION = "Request Revision"


class ApprovalRequest(BaseModel):
    """
    Human approval or rejection of a rule.
    
    FR10.1: Human validation gate - no rule released without sign-off.
    """
    rule_id: str
    decision: ApprovalDecision
    reviewer_id: str = Field(..., description="User ID of the reviewer")
    reviewer_name: str = Field(..., description="Full name for audit trail")
    comments: Optional[str] = Field(None, description="Reviewer's comments")
    reviewed_at: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "rule_id": "R_CA_010B",
                "decision": "Approve",
                "reviewer_id": "UW_12345",
                "reviewer_name": "Jane Smith",
                "comments": "Verified against original guide, logic is correct",
                "reviewed_at": "2024-12-08T12:00:00Z"
            }
        }


class FeedbackSubmission(BaseModel):
    """
    Corrections submitted by humans for model improvement.
    
    FR8.3: Feedback loop - corrections stored as high-value training examples
    for LLM fine-tuning.
    """
    feedback_id: str
    rule_id: str
    original_rule: Rule = Field(..., description="AI-generated rule")
    corrected_rule: Rule = Field(..., description="Human-corrected version")
    correction_type: str = Field(..., description="Type of correction made")
    corrected_by: str = Field(..., description="User who made the correction")
    correction_notes: Optional[str] = None
    submitted_at: datetime = Field(default_factory=datetime.utcnow)
    incorporated_in_training: bool = Field(default=False, description="Whether used for fine-tuning")
    
    class Config:
        json_schema_extra = {
            "example": {
                "feedback_id": "FB_001",
                "rule_id": "R_CA_010B",
                "correction_type": "Operator correction",
                "corrected_by": "Jane Smith",
                "correction_notes": "Changed >= to > based on exact guide wording",
                "incorporated_in_training": False
            }
        }


class ConflictType(str, Enum):
    """Types of rule conflicts"""
    CONTRADICTORY = "Contradictory"
    OVERLAPPING = "Overlapping"
    AMBIGUOUS_PRECEDENCE = "Ambiguous Precedence"
    DUPLICATE = "Duplicate"


class ConflictReport(BaseModel):
    """
    Detected conflict between rules.
    
    FR8.1: Conflict detection across rules.
    """
    conflict_id: str
    conflict_type: ConflictType
    involved_rules: List[str] = Field(..., description="Rule IDs involved in conflict")
    description: str = Field(..., description="Explanation of the conflict")
    severity: str = Field(..., description="Low, Medium, High, Critical")
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    resolved: bool = Field(default=False)
    resolution_notes: Optional[str] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "conflict_id": "CONF_001",
                "conflict_type": "Contradictory",
                "involved_rules": ["R_CA_005A", "R_CA_012C"],
                "description": "Rule R_CA_005A requires driver_age >= 25, but R_CA_012C allows driver_age >= 21",
                "severity": "High",
                "resolved": False
            }
        }


class BiasCategory(str, Enum):
    """Categories of prohibited rating factors"""
    RACE = "Race"
    ETHNICITY = "Ethnicity"
    RELIGION = "Religion"
    GENDER = "Gender"
    SEXUAL_ORIENTATION = "Sexual Orientation"
    NATIONAL_ORIGIN = "National Origin"
    DISABILITY = "Disability"
    AGE_DISCRIMINATION = "Age Discrimination"
    OTHER = "Other"


class BiasAlert(BaseModel):
    """
    Flagged discriminatory or non-compliant language.
    
    FR10.2, FR11.2: Bias monitoring - system flags language related to 
    prohibited rating factors to prevent codification of discriminatory rules.
    """
    alert_id: str
    rule_id: Optional[str] = Field(None, description="Rule ID if already generated")
    source_text: str = Field(..., description="Text containing potential bias")
    bias_category: BiasCategory
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in bias detection")
    flagged_terms: List[str] = Field(..., description="Specific terms that triggered alert")
    context: str = Field(..., description="Surrounding context for review")
    detected_at: datetime = Field(default_factory=datetime.utcnow)
    reviewed: bool = Field(default=False)
    review_outcome: Optional[str] = Field(None, description="False positive, Confirmed, etc.")
    
    class Config:
        json_schema_extra = {
            "example": {
                "alert_id": "BIAS_001",
                "rule_id": "R_GL_023D",
                "source_text": "Special consideration for applicants based on demographic factors...",
                "bias_category": "Race",
                "confidence": 0.82,
                "flagged_terms": ["demographic factors"],
                "context": "Full paragraph containing the flagged language",
                "reviewed": False
            }
        }


class ValidationResult(BaseModel):
    """
    Comprehensive validation result for a rule.
    
    Aggregates all validation checks performed.
    """
    rule_id: str
    is_valid: bool = Field(..., description="Overall validation status")
    confidence_check_passed: bool = Field(..., description="GRCS >= threshold")
    conflict_check_passed: bool = Field(..., description="No conflicts detected")
    bias_check_passed: bool = Field(..., description="No bias detected")
    validation_errors: List[str] = Field(default_factory=list)
    validation_warnings: List[str] = Field(default_factory=list)
    requires_human_review: bool = Field(..., description="Whether HITL required")
    validated_at: datetime = Field(default_factory=datetime.utcnow)
