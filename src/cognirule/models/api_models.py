"""
API Request/Response Pydantic Models

FastAPI endpoint schemas for all API operations.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from .document_models import DocumentMetadata, LineOfBusiness
from .rule_models import Rule, RuleType, ApprovalStatus


class IngestDocumentRequest(BaseModel):
    """
    Request model for document ingestion endpoint.
    
    Note: Actual file upload handled via FastAPI's UploadFile.
    This model contains metadata sent with the multipart request.
    """
    source: str = Field(..., description="Document source system")
    line_of_business: LineOfBusiness
    version: Optional[str] = Field("1.0", description="Document version")
    description: Optional[str] = Field(None, description="Optional document description")


class RuleSearchRequest(BaseModel):
    """
    Query parameters for searching rules.
    """
    line_of_business: Optional[LineOfBusiness] = None
    rule_type: Optional[RuleType] = None
    min_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    max_confidence: Optional[float] = Field(None, ge=0.0, le=1.0)
    approval_status: Optional[ApprovalStatus] = None
    search_text: Optional[str] = Field(None, description="Full-text search in source_text")
    page: int = Field(1, ge=1, description="Page number for pagination")
    page_size: int = Field(20, ge=1, le=100, description="Results per page")


class RuleSearchResponse(BaseModel):
    """
    Paginated search results for rules.
    """
    total_count: int = Field(..., description="Total matching rules")
    page: int
    page_size: int
    total_pages: int
    results: List[Rule] = Field(..., description="Rules on current page")


class ApprovalWorkflowRequest(BaseModel):
    """
    Request to approve or reject a rule.
    """
    decision: str = Field(..., description="'Approve' or 'Reject'")
    reviewer_id: str
    reviewer_name: str
    comments: Optional[str] = None


class ErrorResponse(BaseModel):
    """
    Standardized error response format.
    """
    error_code: str = Field(..., description="Machine-readable error code")
    message: str = Field(..., description="Human-readable error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "error_code": "INVALID_CONFIDENCE_THRESHOLD",
                "message": "Confidence threshold must be between 0.0 and 1.0",
                "details": {
                    "provided_value": 1.5,
                    "min_value": 0.0,
                    "max_value": 1.0
                },
                "timestamp": "2024-12-08T12:00:00Z"
            }
        }


class HealthCheckResponse(BaseModel):
    """
    Health check endpoint response.
    """
    status: str = Field(..., description="'healthy' or 'unhealthy'")
    version: str = Field(..., description="Application version")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    services: Dict[str, str] = Field(..., description="Status of dependent services")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": "2024-12-08T12:00:00Z",
                "services": {
                    "database": "healthy",
                    "llm_provider": "healthy",
                    "cache": "healthy"
                }
            }
        }


class ProcessingStatusResponse(BaseModel):
    """
    Document processing status response.
    """
    document_id: str
    status: str = Field(..., description="'Queued', 'Processing', 'Completed', 'Failed'")
    progress_percentage: float = Field(..., ge=0.0, le=100.0)
    current_stage: Optional[str] = Field(None, description="Current processing stage")
    rules_extracted: int = Field(0, description="Number of rules extracted so far")
    estimated_completion: Optional[datetime] = None
    error_message: Optional[str] = None
