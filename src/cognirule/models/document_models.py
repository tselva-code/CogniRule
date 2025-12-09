"""
Document & Ingestion Pydantic Models

Type-safe data structures for document processing and ingestion.
Implements FR1.0 requirements for document acceptance and metadata tagging.
"""

from datetime import datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field, validator


class DocumentFormat(str, Enum):
    """Supported document formats"""
    PDF = "pdf"
    PNG = "png"
    JPG = "jpg"
    JPEG = "jpeg"
    TIFF = "tiff"


class LineOfBusiness(str, Enum):
    """Insurance lines of business"""
    COMMERCIAL_AUTO = "Commercial Auto"
    GENERAL_LIABILITY = "General Liability"
    PROPERTY = "Property"
    WORKERS_COMP = "Workers Compensation"
    PROFESSIONAL_LIABILITY = "Professional Liability"
    UMBRELLA = "Umbrella"
    OTHER = "Other"


class DocumentMetadata(BaseModel):
    """
    Metadata for source documents.
    
    FR1.0: Tags documents with Source, Date, and other relevant metadata.
    """
    document_id: str = Field(..., description="Unique document identifier")
    filename: str = Field(..., description="Original filename")
    upload_date: datetime = Field(default_factory=datetime.utcnow)
    source: str = Field(..., description="Source system or origin")
    line_of_business: LineOfBusiness = Field(..., description="Insurance LOB")
    version: str = Field(default="1.0", description="Document version")
    file_format: DocumentFormat
    file_size_bytes: int = Field(..., gt=0)
    page_count: Optional[int] = Field(None, description="Total pages for PDFs")
    
    @validator('file_size_bytes')
    def validate_file_size(cls, v):
        """Enforce maximum file size of 100MB"""
        max_size = 100 * 1024 * 1024  # 100MB
        if v > max_size:
            raise ValueError(f"File size {v} exceeds maximum {max_size} bytes")
        return v


class DocumentIngestionRequest(BaseModel):
    """
    API request model for document upload.
    
    Used by the Ingestion Layer API endpoint.
    """
    source: str = Field(..., description="Document source system")
    line_of_business: LineOfBusiness
    version: Optional[str] = Field("1.0", description="Document version")
    # File content handled separately via multipart upload


class DocumentIngestionResponse(BaseModel):
    """
    API response after document ingestion.
    """
    document_id: str
    filename: str
    status: str = Field(..., description="'Processing', 'Completed', 'Failed'")
    message: Optional[str] = None
    metadata: Optional[DocumentMetadata] = None


class DocumentSegment(BaseModel):
    """
    Individual product-specific segment extracted from a document.
    
    FR12.0, FR12.1: Represents segments after intelligent splitting
    of multi-product manuals.
    """
    segment_id: str
    document_id: str = Field(..., description="Parent document ID")
    line_of_business: LineOfBusiness
    title: Optional[str] = Field(None, description="Segment title/heading")
    content: str = Field(..., description="Extracted text content")
    start_page: Optional[int] = None
    end_page: Optional[int] = None
    start_char: int = Field(..., description="Character offset in original")
    end_char: int = Field(..., description="Character offset in original")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Segmentation confidence")


class ProcessedDocument(BaseModel):
    """
    Document after OCR, cleaning, and normalization.
    
    Output of Pre-Processing Layer (Component C).
    """
    document_id: str
    original_metadata: DocumentMetadata
    cleaned_text: str = Field(..., description="Cleaned and normalized text")
    structure_detected: bool = Field(..., description="Whether structure was identified")
    text_quality_score: float = Field(..., ge=0.0, le=1.0, description="OCR/text quality")
    segments: List[DocumentSegment] = Field(default_factory=list)
    processing_timestamp: datetime = Field(default_factory=datetime.utcnow)
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_id": "DOC_2024_001",
                "original_metadata": {
                    "document_id": "DOC_2024_001",
                    "filename": "commercial_auto_guide_2024.pdf",
                    "source": "Underwriting Department",
                    "line_of_business": "Commercial Auto",
                    "file_format": "pdf",
                    "file_size_bytes": 2048576,
                    "page_count": 45
                },
                "cleaned_text": "...",
                "structure_detected": True,
                "text_quality_score": 0.96,
                "segments": []
            }
        }
