"""
Component A: Ingestion Layer

Handles document upload, validation, and initial metadata tagging.
Implements FR1.0 requirements.
"""

import os
import logging
import hashlib
from datetime import datetime
from typing import Optional, BinaryIO
from pathlib import Path

from cognirule.models.document_models import (
    DocumentMetadata,
    DocumentIngestionRequest,
    DocumentIngestionResponse,
    DocumentFormat,
)


logger = logging.getLogger(__name__)


class DocumentValidator:
    """
    Validates uploaded documents for integrity and format compliance.
    """
    
    # Maximum file size: 100MB
    MAX_FILE_SIZE = 100 * 1024 * 1024
    
    # Supported MIME types
    SUPPORTED_FORMATS = {
        DocumentFormat.PDF: ["application/pdf"],
        DocumentFormat.PNG: ["image/png"],
        DocumentFormat.JPG: ["image/jpeg"],
        DocumentFormat.JPEG: ["image/jpeg"],
        DocumentFormat.TIFF: ["image/tiff"],
    }
    
    def validate_file_size(self, file_size: int) -> tuple[bool, Optional[str]]:
        """
        Validate file size is within limits.
        
        Args:
            file_size: Size in bytes
            
        Returns:
            tuple: (is_valid, error_message)
        """
        if file_size <= 0:
            return False, "File is empty"
        
        if file_size > self.MAX_FILE_SIZE:
            return False, f"File size {file_size} exceeds maximum {self.MAX_FILE_SIZE} bytes"
        
        return True, None
    
    def validate_format(self, filename: str) -> tuple[bool, Optional[DocumentFormat], Optional[str]]:
        """
        Validate file format based on extension.
        
        Args:
            filename: Original filename
            
        Returns:
            tuple: (is_valid, document_format, error_message)
        """
        extension = Path(filename).suffix.lower().lstrip('.')
        
        try:
            doc_format = DocumentFormat(extension)
            return True, doc_format, None
        except ValueError:
            supported = ", ".join(f.value for f in DocumentFormat)
            return False, None, f"Unsupported format '.{extension}'. Supported: {supported}"
    
    def validate(
        self, 
        filename: str, 
        file_size: int
    ) -> tuple[bool, Optional[DocumentFormat], Optional[str]]:
        """
        Complete validation of uploaded document.
        
        Args:
            filename: Original filename
            file_size: File size in bytes
            
        Returns:
            tuple: (is_valid, document_format, error_message)
        """
        # Validate size
        size_valid, size_error = self.validate_file_size(file_size)
        if not size_valid:
            return False, None, size_error
        
        # Validate format
        format_valid, doc_format, format_error = self.validate_format(filename)
        if not format_valid:
            return False, None, format_error
        
        logger.info(f"Validation passed for '{filename}' ({file_size} bytes, {doc_format})")
        return True, doc_format, None


class MetadataExtractor:
    """
    Extracts and enriches document metadata.
    """
    
    def extract_metadata(
        self,
        filename: str,
        file_size: int,
        file_format: DocumentFormat,
        ingestion_request: DocumentIngestionRequest,
        document_id: Optional[str] = None,
    ) -> DocumentMetadata:
        """
        Create comprehensive metadata for the document.
        
        Args:
            filename: Original filename
            file_size: File size in bytes
            file_format: Detected format
            ingestion_request: User-provided metadata
            document_id: Optional preset document ID
            
        Returns:
            DocumentMetadata instance
        """
        if document_id is None:
            # Generate unique document ID based on filename and timestamp
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            doc_id = f"DOC_{timestamp}_{hashlib.md5(filename.encode()).hexdigest()[:8]}"
        else:
            doc_id = document_id
        
        metadata = DocumentMetadata(
            document_id=doc_id,
            filename=filename,
            upload_date=datetime.utcnow(),
            source=ingestion_request.source,
            line_of_business=ingestion_request.line_of_business,
            version=ingestion_request.version or "1.0",
            file_format=file_format,
            file_size_bytes=file_size,
            page_count=None,  # Will be populated after OCR/PDF processing
        )
        
        logger.info(f"Created metadata for document {doc_id}")
        return metadata


class DocumentStorage:
    """
    Manages physical storage of uploaded documents.
    """
    
    def __init__(self, storage_path: str = "./storage/documents"):
        """
        Initialize document storage.
        
        Args:
            storage_path: Base path for document storage
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)
    
    def save_document(
        self, 
        document_id: str, 
        file_content: BinaryIO,
        file_format: DocumentFormat
    ) -> Path:
        """
        Save document to storage.
        
        Args:
            document_id: Unique document identifier
            file_content: Binary file content
            file_format: Document format
            
        Returns:
            Path: Absolute path to saved file
        """
        filename = f"{document_id}.{file_format.value}"
        file_path = self.storage_path / filename
        
        with open(file_path, 'wb') as f:
            # Read and write in chunks to handle large files
            while chunk := file_content.read(8192):
                f.write(chunk)
        
        logger.info(f"Saved document to {file_path}")
        return file_path.absolute()
    
    def get_document_path(self, document_id: str, file_format: DocumentFormat) -> Path:
        """
        Get path to a stored document.
        
        Args:
            document_id: Document identifier
            file_format: Document format
            
        Returns:
            Path to document
        """
        filename = f"{document_id}.{file_format.value}"
        return self.storage_path / filename


class DocumentIngestion:
    """
    Main orchestrator for document ingestion process.
    
    Coordinates validation, metadata extraction, and storage.
    FR1.0: Accepts documents and tags with initial metadata.
    """
    
    def __init__(self, storage_path: str = "./storage/documents"):
        """
        Initialize ingestion layer.
        
        Args:
            storage_path: Path for document storage
        """
        self.validator = DocumentValidator()
        self.metadata_extractor = MetadataExtractor()
        self.storage = DocumentStorage(storage_path)
    
    def ingest_document(
        self,
        filename: str,
        file_content: BinaryIO,
        file_size: int,
        ingestion_request: DocumentIngestionRequest,
    ) -> DocumentIngestionResponse:
        """
        Complete document ingestion workflow.
        
        Steps:
        1. Validate document (size, format)
        2. Extract metadata
        3. Save to storage
        4. Return response with document ID
        
        Args:
            filename: Original filename
            file_content: Binary file content
            file_size: File size in bytes
            ingestion_request: User-provided metadata
            
        Returns:
            DocumentIngestionResponse with status and metadata
        """
        logger.info(f"Starting ingestion for '{filename}'")
        
        try:
            # Step 1: Validation
            is_valid, doc_format, error_msg = self.validator.validate(filename, file_size)
            if not is_valid:
                logger.error(f"Validation failed: {error_msg}")
                return DocumentIngestionResponse(
                    document_id="",
                    filename=filename,
                    status="Failed",
                    message=error_msg,
                    metadata=None,
                )
            
            # Step 2: Extract metadata
            metadata = self.metadata_extractor.extract_metadata(
                filename=filename,
                file_size=file_size,
                file_format=doc_format,
                ingestion_request=ingestion_request,
            )
            
            # Step 3: Save to storage
            self.storage.save_document(
                document_id=metadata.document_id,
                file_content=file_content,
                file_format=doc_format,
            )
            
            logger.info(f"Successfully ingested document {metadata.document_id}")
            
            return DocumentIngestionResponse(
                document_id=metadata.document_id,
                filename=filename,
                status="Processing",  # Will be updated by downstream components
                message="Document accepted and queued for processing",
                metadata=metadata,
            )
        
        except Exception as e:
            logger.exception(f"Unexpected error during ingestion: {e}")
            return DocumentIngestionResponse(
                document_id="",
                filename=filename,
                status="Failed",
                message=f"Internal error: {str(e)}",
                metadata=None,
            )
