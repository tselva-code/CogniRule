"""
Component E: Validation & Governance

HITL workflows, conflict detection, bias monitoring, and approval tracking.
Implements FR7.3, FR8.1, FR8.3, FR10.1, FR10.2 requirements.
"""

import logging
from typing import List, Optional
from datetime import datetime
from collections import defaultdict

from cognirule.models.rule_models import Rule, ApprovalStatus
from cognirule.models.validation_models import (
    ReviewQueueItem,
    ReviewPriority,
    ApprovalRequest,
    ApprovalDecision,
    FeedbackSubmission,
    ConflictReport,
    ConflictType,
    BiasAlert,
    BiasCategory,
    ValidationResult,
)
from cognirule.prompts import PromptManager
from cognirule.engine import LLMProvider


logger = logging.getLogger(__name__)


class HITLManager:
    """
    Manages Human-in-the-Loop review queue.
    
    FR7.3: Routes rules with GRCS < 85% to human review.
    """
    
    def __init__(self, confidence_threshold: float = 0.85):
        """
        Initialize HITL manager.
        
        Args:
            confidence_threshold: Minimum GRCS for auto-approval
        """
        self.confidence_threshold = confidence_threshold
        self.queue: List[ReviewQueueItem] = []
        self._queue_counter = 0
    
    def check_requires_review(self, rule: Rule) -> tuple[bool, str]:
        """
        Check if rule requires human review.
        
        Args:
            rule: Rule to check
            
        Returns:
            tuple: (requires_review, reason)
        """
        grcs = rule.get_grcs()
        
        if grcs < self.confidence_threshold:
            reason = f"Low confidence score ({grcs:.2f} < {self.confidence_threshold})"
            
            # Identify weakest component
            scores = rule.metadata.component_scores
            if scores.logic_score < 0.80:
                reason += f" - Logic uncertainty ({scores.logic_score:.2f})"
            if scores.syntax_score < 0.80:
                reason += f" -Syntax uncertainty ({scores.syntax_score:.2f})"
            if scores.trace_score < 0.60:
                reason += f" - Source ambiguity ({scores.trace_score:.2f})"
            
            return True, reason
        
        return False, ""
    
    def add_to_queue(self, rule: Rule, priority: ReviewPriority = ReviewPriority.MEDIUM) -> ReviewQueueItem:
        """
        Add rule to HITL review queue.
        
        Args:
            rule: Rule requiring review
            priority: Review priority
            
        Returns:
            ReviewQueueItem
        """
        requires_review, reason = self.check_requires_review(rule)
        
        if not requires_review:
            reason = "Manual review requested"
        
        self._queue_counter += 1
        queue_item = ReviewQueueItem(
            queue_item_id=f"QUEUE_{self._queue_counter:06d}",
            rule=rule,
            reason=reason,
            priority=priority,
            queued_at=datetime.utcnow(),
        )
        
        self.queue.append(queue_item)
        logger.info(f"Added {rule.rule_id} to HITL queue: {reason}")
        
        return queue_item
    
    def get_queue(self, assigned_to: Optional[str] = None) -> List[ReviewQueueItem]:
        """
        Retrieve review queue, optionally filtered by assignee.
        
        Args:
            assigned_to: Optional filter by assigned user
            
        Returns:
            List of queue items
        """
        if assigned_to:
            return [item for item in self.queue if item.assigned_to == assigned_to]
        return self.queue.copy()
    
    def assign_review(self, queue_item_id: str, reviewer_id: str):
        """
        Assign queue item to a reviewer.
        
        Args:
            queue_item_id: Queue item ID
            reviewer_id: Reviewer user ID
        """
        for item in self.queue:
            if item.queue_item_id == queue_item_id:
                item.assigned_to = reviewer_id
                item.assigned_at = datetime.utcnow()
                logger.info(f"Assigned {queue_item_id} to {reviewer_id}")
                break


class ConflictDetector:
    """
    Detects conflicts between rules.
    
    FR8.1: Identifies contradictory or overlapping rules.
    """
    
    def __init__(self, llm_provider: Optional[LLMProvider] = None):
        """
        Initialize conflict detector.
        
        Args:
            llm_provider: Optional LLM for semantic conflict detection
        """
        self.llm = llm_provider
    
    def detect_conflicts(self, rules: List[Rule]) -> List[ConflictReport]:
        """
        Detect conflicts across a set of rules.
        
        Args:
            rules: List of rules to analyze
            
        Returns:
            List of detected conflicts
        """
        conflicts = []
        
        # Group by LOB for efficient comparison
        rules_by_lob = defaultdict(list)
        for rule in rules:
            rules_by_lob[rule.line_of_business].append(rule)
        
        # Check within each LOB
        for lob, lob_rules in rules_by_lob.items():
            for i, rule1 in enumerate(lob_rules):
                for rule2 in lob_rules[i+1:]:
                    conflict = self._check_pair(rule1, rule2)
                    if conflict:
                        conflicts.append(conflict)
        
        logger.info(f"Detected {len(conflicts)} conflicts across {len(rules)} rules")
        return conflicts
    
    def _check_pair(self, rule1: Rule, rule2: Rule) -> Optional[ConflictReport]:
        """
        Check for conflicts between two rules.
        
        Args:
            rule1: First rule
            rule2: Second rule
            
        Returns:
            ConflictReport if conflict detected, None otherwise
        """
        # Simple rule-based conflict detection
        # In production, use LLM for semantic analysis
        
        # Check for duplicate rule IDs
        if rule1.rule_id == rule2.rule_id:
            return ConflictReport(
                conflict_id=f"CONF_{rule1.rule_id}_{rule2.rule_id}",
                conflict_type=ConflictType.DUPLICATE,
                involved_rules=[rule1.rule_id, rule2.rule_id],
                description="Duplicate rule IDs detected",
                severity="Critical",
            )
        
        # Check for contradictory actions on similar conditions
        # (Simplified - real implementation would use semantic similarity)
        if (rule1.rule_type == rule2.rule_type and 
            rule1.action.action_type != rule2.action.action_type):
            return ConflictReport(
                conflict_id=f"CONF_{rule1.rule_id}_{rule2.rule_id}",
                conflict_type=ConflictType.CONTRADICTORY,
                involved_rules=[rule1.rule_id, rule2.rule_id],
                description=f"Same rule type but different actions: {rule1.action.action_type} vs {rule2.action.action_type}",
                severity="Medium",
            )
        
        return None


class BiasMonitor:
    """
    Monitors for prohibited rating factors and discriminatory language.
    
    FR10.2, FR11.2: Prevents codification of biased rules.
    """
    
    # Keywords that may indicate bias
    BIAS_KEYWORDS = {
        BiasCategory.RACE: ["race", "racial", "ethnicity", "ethnic"],
        BiasCategory.GENDER: ["gender", "male", "female", "sex"],
        BiasCategory.RELIGION: ["religion", "religious", "faith"],
        BiasCategory.NATIONAL_ORIGIN: ["nationality", "national origin", "country of origin"],
        BiasCategory.DISABILITY: ["disability", "disabled", "handicap"],
    }
    
    def __init__(self, llm_provider: Optional[LLMProvider] = None, prompt_manager: Optional[PromptManager] = None):
        """
        Initialize bias monitor.
        
        Args:
            llm_provider: Optional LLM for semantic bias detection
            prompt_manager: Optional prompt manager
        """
        self.llm = llm_provider
        self.prompt_manager = prompt_manager or PromptManager()
    
    def check_for_bias(self, source_text: str) -> List[BiasAlert]:
        """
        Check source text for potential bias.
        
        Args:
            source_text: Text to analyze
            
        Returns:
            List of bias alerts (empty if none detected)
        """
        alerts = []
        text_lower = source_text.lower()
        
        # Keyword-based detection
        for category, keywords in self.BIAS_KEYWORDS.items():
            flagged = [kw for kw in keywords if kw in text_lower]
            
            if flagged:
                alert = BiasAlert(
                    alert_id=f"BIAS_{category.value}_{hash(source_text) % 100000:05d}",
                    source_text=source_text,
                    bias_category=category,
                    confidence=0.7,  # Lower confidence for keyword-based
                    flagged_terms=flagged,
                    context=source_text[:200],  # First 200 chars
                )
                alerts.append(alert)
        
        if alerts:
            logger.warning(f"Detected {len(alerts)} potential bias alerts")
        
        return alerts


class ApprovalWorkflow:
    """
    Tracks rule approval lifecycle.
    
    FR10.1: No rule released without human sign-off.
    """
    
    def __init__(self):
        """Initialize approval workflow"""
        self.approvals: List[ApprovalRequest] = []
    
    def submit_approval(self, approval_request: ApprovalRequest, rule: Rule):
        """
        Process approval/rejection decision.
        
        Args:
            approval_request: Approval decision
            rule: Rule being reviewed
        """
        self.approvals.append(approval_request)
        
        # Update rule metadata
        if approval_request.decision == ApprovalDecision.APPROVE:
            rule.metadata.approval_status = ApprovalStatus.APPROVED
            rule.metadata.approved_by = approval_request.reviewer_name
            rule.metadata.approved_at = approval_request.reviewed_at
            logger.info(f"Rule {rule.rule_id} approved by {approval_request.reviewer_name}")
        
        elif approval_request.decision == ApprovalDecision.REJECT:
            rule.metadata.approval_status = ApprovalStatus.REJECTED
            rule.metadata.rejection_reason = approval_request.comments
            logger.info(f"Rule {rule.rule_id} rejected: {approval_request.comments}")
        
        else:  # REQUEST_REVISION
            rule.metadata.approval_status = ApprovalStatus.NEEDS_REVISION
            logger.info(f"Rule {rule.rule_id} needs revision")


class FeedbackCollector:
    """
    Collects human corrections for model improvement.
    
    FR8.3: Feedback loop for LLM fine-tuning.
    """
    
    def __init__(self):
        """Initialize feedback collector"""
        self.feedback: List[FeedbackSubmission] = []
        self._feedback_counter = 0
    
    def submit_feedback(
        self,
        rule_id: str,
        original_rule: Rule,
        corrected_rule: Rule,
        correction_type: str,
        corrected_by: str,
        notes: Optional[str] = None
    ) -> FeedbackSubmission:
        """
        Submit correction feedback.
        
        Args:
            rule_id: Rule ID
            original_rule: AI-generated rule
            corrected_rule: Human-corrected version
            correction_type: Type of correction
            corrected_by: User who corrected
            notes: Optional notes
            
        Returns:
            FeedbackSubmission
        """
        self._feedback_counter += 1
        
        feedback = FeedbackSubmission(
            feedback_id=f"FB_{self._feedback_counter:06d}",
            rule_id=rule_id,
            original_rule=original_rule,
            corrected_rule=corrected_rule,
            correction_type=correction_type,
            corrected_by=corrected_by,
            correction_notes=notes,
        )
        
        self.feedback.append(feedback)
        logger.info(f"Collected feedback {feedback.feedback_id} for rule {rule_id}")
        
        return feedback


class ValidationGovernance:
    """
    Main validation and governance orchestrator.
    
    Coordinates HITL, conflict detection, bias monitoring, and approvals.
    """
    
    def __init__(
        self,
        confidence_threshold: float = 0.85,
        llm_provider: Optional[LLMProvider] = None,
        prompt_manager: Optional[PromptManager] = None
    ):
        """
        Initialize validation and governance.
        
        Args:
            confidence_threshold: GRCS threshold for HITL
            llm_provider: Optional LLM provider
            prompt_manager: Optional prompt manager
        """
        self.hitl_manager = HITLManager(confidence_threshold)
        self.conflict_detector = ConflictDetector(llm_provider)
        self.bias_monitor = BiasMonitor(llm_provider, prompt_manager)
        self.approval_workflow = ApprovalWorkflow()
        self.feedback_collector = FeedbackCollector()
    
    def validate_rule(self, rule: Rule) -> ValidationResult:
        """
        Comprehensive validation of a rule.
        
        Args:
            rule: Rule to validate
            
        Returns:
            ValidationResult
        """
        errors = []
        warnings = []
        
        # Check 1: Confidence threshold
        confidence_passed = rule.get_grcs() >= self.hitl_manager.confidence_threshold
        if not confidence_passed:
            warnings.append(f"Low confidence: {rule.get_grcs():.2f}")
        
        # Check 2: Bias detection
        bias_alerts = self.bias_monitor.check_for_bias(rule.source_text)
        bias_passed = len(bias_alerts) == 0
        if not bias_passed:
            for alert in bias_alerts:
                warnings.append(f"Potential bias: {alert.bias_category.value}")
        
        # Check 3: Structural validation
        if not rule.conditions:
            errors.append("No conditions specified")
        
        # Overall status
        is_valid = len(errors) == 0
        requires_review = not confidence_passed or not bias_passed or not is_valid
        
        return ValidationResult(
            rule_id=rule.rule_id,
            is_valid=is_valid,
            confidence_check_passed=confidence_passed,
            conflict_check_passed=True,  # Set after batch conflict detection
            bias_check_passed=bias_passed,
            validation_errors=errors,
            validation_warnings=warnings,
            requires_human_review=requires_review,
        )
