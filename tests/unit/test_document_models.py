"""
Unit Tests for Document Models
"""

import pytest
from datetime import datetime
from cognirule.models.document_models import (
    DocumentMetadata,
    DocumentIngestionRequest,
    DocumentFormat,
    LineOfBusiness,
    DocumentSegment,
    ProcessedDocument,
)


class TestDocumentMetadata:
    """Test DocumentMetadata model"""
    
    def test_valid_metadata(self):
        """Test creating valid metadata"""
        metadata = DocumentMetadata(
            document_id="DOC_TEST_001",
            filename="test_guide.pdf",
            source="Test Source",
            line_of_business=LineOfBusiness.COMMERCIAL_AUTO,
            file_format=DocumentFormat.PDF,
            file_size_bytes=1024000,
            page_count=10
        )
        
        assert metadata.document_id == "DOC_TEST_001"
        assert metadata.filename == "test_guide.pdf"
        assert metadata.file_format == DocumentFormat.PDF
    
    def test_file_size_validation_too_large(self):
        """Test file size limit enforcement (100MB)"""
        max_size = 100 * 1024 * 1024
        
        # Should succeed at limit
        metadata = DocumentMetadata(
            document_id="DOC_TEST_002",
            filename="large.pdf",
            source="Test",
            line_of_business=LineOfBusiness.PROPERTY,
            file_format=DocumentFormat.PDF,
            file_size_bytes=max_size,
        )
        assert metadata.file_size_bytes == max_size
        
        # Should fail over limit
        with pytest.raises(ValueError, match="exceeds maximum"):
            DocumentMetadata(
                document_id="DOC_TEST_003",
                filename="toolarge.pdf",
                source="Test",
                line_of_business=LineOfBusiness.PROPERTY,
                file_format=DocumentFormat.PDF,
                file_size_bytes=max_size + 1,
            )
    
    def test_default_version(self):
        """Test default version is 1.0"""
        metadata = DocumentMetadata(
            document_id="DOC_TEST_004",
            filename="test.pdf",
            source="Test",
            line_of_business=LineOfBusiness.GENERAL_LIABILITY,
            file_format=DocumentFormat.PDF,
            file_size_bytes=1024,
        )
        
        assert metadata.version == "1.0"


class TestDocumentIngestionRequest:
    """Test DocumentIngestionRequest model"""
    
    def test_valid_request(self):
        """Test creating valid ingestion request"""
        request = DocumentIngestionRequest(
            source="Underwriting Department",
            line_of_business=LineOfBusiness.COMMERCIAL_AUTO,
            version="2024.1"
        )
        
        assert request.source == "Underwriting Department"
        assert request.line_of_business == LineOfBusiness.COMMERCIAL_AUTO
        assert request.version == "2024.1"
    
    def test_default_version(self):
        """Test default version"""
        request = DocumentIngestionRequest(
            source="Test",
            line_of_business=LineOfBusiness.PROPERTY,
        )
        
        assert request.version == "1.0"


class TestDocumentSegment:
    """Test DocumentSegment model"""
    
    def test_valid_segment(self):
        """Test creating valid segment"""
        segment = DocumentSegment(
            segment_id="SEG_001",
            document_id="DOC_TEST_001",
            line_of_business=LineOfBusiness.COMMERCIAL_AUTO,
            title="Driver Eligibility Requirements",
            content="Drivers must be at least 25 years old...",
            start_char=0,
            end_char=100,
            confidence_score=0.95
        )
        
        assert segment.segment_id == "SEG_001"
        assert segment.confidence_score == 0.95
    
    def test_confidence_score_validation(self):
        """Test confidence score must be between 0 and 1"""
        # Valid scores
        for score in [0.0, 0.5, 1.0]:
            segment = DocumentSegment(
                segment_id="SEG_TEST",
                document_id="DOC_TEST",
                line_of_business=LineOfBusiness.PROPERTY,
                content="Test",
                start_char=0,
                end_char=10,
                confidence_score=score
            )
            assert segment.confidence_score == score
        
        # Invalid scores
        for invalid_score in [-0.1, 1.1, 2.0]:
            with pytest.raises(ValueError):
                DocumentSegment(
                    segment_id="SEG_TEST",
                    document_id="DOC_TEST",
                    line_of_business=LineOfBusiness.PROPERTY,
                    content="Test",
                    start_char=0,
                    end_char=10,
                    confidence_score=invalid_score
                )


class TestProcessedDocument:
    """Test ProcessedDocument model"""
    
    def test_valid_processed_document(self):
        """Test creating valid processed document"""
        metadata = DocumentMetadata(
            document_id="DOC_TEST_001",
            filename="test.pdf",
            source="Test",
            line_of_business=LineOfBusiness.COMMERCIAL_AUTO,
            file_format=DocumentFormat.PDF,
            file_size_bytes=1024,
        )
        
        doc = ProcessedDocument(
            document_id="DOC_TEST_001",
            original_metadata=metadata,
            cleaned_text="This is cleaned text.",
            structure_detected=True,
            text_quality_score=0.95,
            segments=[]
        )
        
        assert doc.document_id == "DOC_TEST_001"
        assert doc.text_quality_score == 0.95
        assert doc.structure_detected is True


class TestEnums:
    """Test enum values"""
    
    def test_document_format_enum(self):
        """Test DocumentFormat enum values"""
        assert DocumentFormat.PDF.value == "pdf"
        assert DocumentFormat.PNG.value == "png"
        assert DocumentFormat.JPG.value == "jpg"
    
    def test_line_of_business_enum(self):
        """Test LineOfBusiness enum values"""
        assert LineOfBusiness.COMMERCIAL_AUTO.value == "Commercial Auto"
        assert LineOfBusiness.GENERAL_LIABILITY.value == "General Liability"
        assert LineOfBusiness.PROPERTY.value == "Property"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
