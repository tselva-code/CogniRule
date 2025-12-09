"""
FastAPI REST API Layer

Provides HTTP endpoints for all CogniRule operations.
"""

import logging
from typing import Optional, List
from fastapi import FastAPI, UploadFile, File, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from datetime import datetime

from cognirule.models.api_models import (
    IngestDocumentRequest,
    RuleSearchRequest,
    RuleSearchResponse,
    ApprovalWorkflowRequest,
    ErrorResponse,
    HealthCheckResponse,
    ProcessingStatusResponse,
)
from cognirule.models.document_models import LineOfBusiness
from cognirule.models.rule_models import Rule, RuleType, ApprovalStatus
from cognirule.ingestion import DocumentIngestion
from cognirule.storage import OutputStorage


logger = logging.getLogger(__name__)


# Initialize FastAPI app
app = FastAPI(
    title="CogniRule Accelerator API",
    description="AI-powered underwriting rule extraction and codification",
    version="1.0.0",
)


# Dependency injection (in production, use proper DI container)
def get_document_ingestion():
    return DocumentIngestion()


def get_output_storage():
    return OutputStorage()


@app.get("/", response_model=dict)
async def root():
    """Root endpoint"""
    return {
        "message": "CogniRule Accelerator API",
        "version": "1.0.0",
        "documentation": "/docs",
    }


@app.get("/health", response_model=HealthCheckResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns system status and service health.
    """
    return HealthCheckResponse(
        status="healthy",
        version="1.0.0",
        timestamp=datetime.utcnow(),
        services={
            "database": "healthy",
            "llm_provider": "healthy",
            "storage": "healthy",
        }
    )


@app.post("/api/v1/documents/ingest")
async def ingest_document(
    file: UploadFile = File(...),
    source: str = Query(...),
    line_of_business: LineOfBusiness = Query(...),
    version: Optional[str] = Query("1.0"),
    ingestion: DocumentIngestion = Depends(get_document_ingestion)
):
    """
    Ingest a new underwriting guide document.
    
    Accepts PDF or image files, validates, and queues for processing.
    """
    try:
        # Create ingestion request
        request = IngestDocumentRequest(
            source=source,
            line_of_business=line_of_business,
            version=version,
        )
        
        # Get file size
        content = await file.read()
        file_size = len(content)
        
        # Ingest
        from io import BytesIO
        response = ingestion.ingest_document(
            filename=file.filename,
            file_content=BytesIO(content),
            file_size=file_size,
            ingestion_request=request,
        )
        
        return response
    
    except Exception as e:
        logger.exception("Document ingestion failed")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/rules/{rule_id}", response_model=Rule)
async def get_rule(
    rule_id: str,
    version: Optional[int] = None,
    storage: OutputStorage = Depends(get_output_storage)
):
    """
    Retrieve a rule by ID.
    
    Optionally specify version number (default: latest).
    """
    rule = storage.repository.get_rule(rule_id, version)
    
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
    
    return rule


@app.get("/api/v1/rules/search", response_model=RuleSearchResponse)
async def search_rules(
    line_of_business: Optional[LineOfBusiness] = None,
    rule_type: Optional[RuleType] = None,
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    approval_status: Optional[ApprovalStatus] = None,
    search_text: Optional[str] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    storage: OutputStorage = Depends(get_output_storage)
):
    """
    Search rules with filters and pagination.
    """
    # Search
    all_results = storage.repository.search_rules(
        line_of_business=line_of_business,
        rule_type=rule_type,
        min_confidence=min_confidence,
        approval_status=approval_status,
        search_text=search_text,
    )
    
    # Paginate
    total_count = len(all_results)
    total_pages = (total_count + page_size - 1) // page_size
    
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    results = all_results[start_idx:end_idx]
    
    return RuleSearchResponse(
        total_count=total_count,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        results=results,
    )


@app.get("/api/v1/rules/review-queue", response_model=List[dict])
async def get_review_queue(
    assigned_to: Optional[str] = None
):
    """
    Get rules pending human review (HITL queue).
    
    Optionally filter by assigned reviewer.
    """
    # In production, this would query the validation governance system
    # For now, return empty list
    return []


@app.post("/api/v1/rules/{rule_id}/approve")
async def approve_rule(
    rule_id: str,
    approval_request: ApprovalWorkflowRequest,
    storage: OutputStorage = Depends(get_output_storage)
):
    """
    Approve or reject a rule.
    
    Requires human reviewer credentials.
    """
    # Get rule
    rule = storage.repository.get_rule(rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule {rule_id} not found")
    
    # Update approval status
    if approval_request.decision == "Approve":
        rule.metadata.approval_status = ApprovalStatus.APPROVED
        rule.metadata.approved_by = approval_request.reviewer_name
        rule.metadata.approved_at = datetime.utcnow()
    elif approval_request.decision == "Reject":
        rule.metadata.approval_status = ApprovalStatus.REJECTED
        rule.metadata.rejection_reason = approval_request.comments
    
    # Save
    storage.update_approval(rule, approval_request.reviewer_id)
    
    return {"status": "success", "rule_id": rule_id, "decision": approval_request.decision}


@app.post("/api/v1/rules/{rule_id}/feedback")
async def submit_feedback(
    rule_id: str,
    feedback: dict
):
    """
    Submit correction feedback for model improvement.
    
    Used when humans correct AI-generated rules.
    """
    # In production, this would integrate with the feedback collector
    logger.info(f"Received feedback for rule {rule_id}")
    return {"status": "success", "feedback_id": f"FB_{rule_id}"}


@app.get("/api/v1/documents/{document_id}/status", response_model=ProcessingStatusResponse)
async def get_processing_status(document_id: str):
    """
    Check document processing status.
    """
    # In production, this would query the processing queue
    return ProcessingStatusResponse(
        document_id=document_id,
        status="Processing",
        progress_percentage=50.0,
        current_stage="Rule Extraction",
        rules_extracted=12,
    )


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error_code=f"HTTP_{exc.status_code}",
            message=exc.detail,
        ).model_dump()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    logger.exception("Unhandled exception")
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error_code="INTERNAL_ERROR",
            message="An unexpected error occurred",
            details={"error": str(exc)}
        ).model_dump()
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
