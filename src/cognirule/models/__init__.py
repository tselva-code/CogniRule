"""
Pydantic Models & Data Schemas

Type-safe data structures for all CogniRule components.
"""

from .document_models import (
    DocumentMetadata,
    DocumentIngestionRequest,
    DocumentIngestionResponse,
    DocumentSegment,
    ProcessedDocument,
)

from .rule_models import (
    ConditionOperator,
    LogicalOperator,
    Condition,
    Action,
    ComponentScores,
    RuleMetadata,
    Rule,
)

from .validation_models import (
    ReviewQueueItem,
    ApprovalRequest,
    FeedbackSubmission,
    ConflictReport,
    BiasAlert,
)

from .api_models import (
    IngestDocumentRequest,
    RuleSearchRequest,
    RuleSearchResponse,
    ApprovalWorkflowRequest,
    ErrorResponse,
)

__all__ = [
    # Document models
    "DocumentMetadata",
    "DocumentIngestionRequest",
    "DocumentIngestionResponse",
    "DocumentSegment",
    "ProcessedDocument",
    # Rule models
    "ConditionOperator",
    "LogicalOperator",
    "Condition",
    "Action",
    "ComponentScores",
    "RuleMetadata",
    "Rule",
    # Validation models
    "ReviewQueueItem",
    "ApprovalRequest",
    "FeedbackSubmission",
    "ConflictReport",
    "BiasAlert",
    # API models
    "IngestDocumentRequest",
    "RuleSearchRequest",
    "RuleSearchResponse",
    "ApprovalWorkflowRequest",
    "ErrorResponse",
]
