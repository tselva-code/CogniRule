"""
Component C: Pre-Processing Layer

Performs OCR, text cleaning, and structural normalization.
Implements FR1.0 requirements for preparing documents for rule extraction.
"""

import logging
import re
from typing import List, Optional, Tuple
from pathlib import Path

from cognirule.models.document_models import (
    DocumentMetadata,
    ProcessedDocument,
    DocumentFormat,
)


logger = logging.getLogger(__name__)


class OCRProcessor:
    """
    Handles image-to-text conversion using Tesseract OCR.
    
    Note: Tesseract must be installed separately:
    - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
    - Linux/Mac: `apt-get install tesseract-ocr` or `brew install tesseract`
    """
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """
        Initialize OCR processor.
        
        Args:
            tesseract_path: Optional path to tesseract executable
        """
        self.tesseract_path = tesseract_path
        try:
            import pytesseract
            if tesseract_path:
                pytesseract.pytesseract.tesseract_cmd = tesseract_path
            self.pytesseract = pytesseract
            self.available = True
        except ImportError:
            logger.warning("pytesseract not available - OCR will be disabled")
            self.pytesseract = None
            self.available = False
    
    def process_image(self, image_path: Path) -> Tuple[str, float]:
        """
        Extract text from image file using OCR.
        
        Args:
            image_path: Path to image file
            
        Returns:
            tuple: (extracted_text, quality_score)
        """
        if not self.available:
            raise RuntimeError("OCR not available - pytesseract not installed")
        
        try:
            from PIL import Image
            
            image = Image.open(image_path)
            
            # Perform OCR
            text = self.pytesseract.image_to_string(image)
            
            # Get confidence scores for quality assessment
            try:
                data = self.pytesseract.image_to_data(image, output_type=self.pytesseract.Output.DICT)
                confidences = [int(conf) for conf in data['conf'] if conf != '-1']
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                quality_score = avg_confidence / 100.0  # Normalize to 0-1
            except Exception:
                quality_score = 0.8  # Default if detailed data unavailable
            
            logger.info(f"OCR extracted {len(text)} characters with quality {quality_score:.2f}")
            return text, quality_score
        
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            raise
    
    def process_pdf_images(self, pdf_path: Path) -> Tuple[str, float]:
        """
        Extract text from scanned PDF using OCR.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            tuple: (extracted_text, quality_score)
        """
        if not self.available:
            raise RuntimeError("OCR not available - pytesseract not installed")
        
        try:
            import fitz  # PyMuPDF
            from PIL import Image
            import io
            
            doc = fitz.open(pdf_path)
            all_text = []
            all_confidences = []
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # Convert page to image
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                image = Image.open(io.BytesIO(img_data))
                
                # OCR the page
                text = self.pytesseract.image_to_string(image)
                all_text.append(text)
                
                # Get confidence
                try:
                    data = self.pytesseract.image_to_data(image, output_type=self.pytesseract.Output.DICT)
                    confidences = [int(conf) for conf in data['conf'] if conf != '-1']
                    if confidences:
                        all_confidences.extend(confidences)
                except Exception:
                    pass
            
            combined_text = "\n\n".join(all_text)
            avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0.8
            quality_score = avg_confidence / 100.0
            
            logger.info(f"OCR processed {len(doc)} pages")
            return combined_text, quality_score
        
        except Exception as e:
            logger.error(f"PDF OCR failed: {e}")
            raise


class PDFTextExtractor:
    """
    Extracts text from PDF files (native text, not scanned images).
    """
    
    def extract_text(self, pdf_path: Path) -> Tuple[str, int]:
        """
        Extract native text from PDF.
        
        Args:
            pdf_path: Path to PDF file
            
        Returns:
            tuple: (extracted_text, page_count)
        """
        try:
            import fitz  # PyMuPDF
            
            doc = fitz.open(pdf_path)
            all_text = []
            
            for page in doc:
                text = page.get_text()
                all_text.append(text)
            
            page_count = len(doc)
            combined_text = "\n\n".join(all_text)
            
            logger.info(f"Extracted {len(combined_text)} characters from {page_count} pages")
            return combined_text, page_count
        
        except Exception as e:
            logger.error(f"PDF text extraction failed: {e}")
            raise


class TextCleaner:
    """
    Cleans and normalizes extracted text.
    """
    
    def clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Operations:
        - Remove excessive whitespace
        - Normalize line breaks
        - Remove artifacts (form feed, non-breaking spaces)
        - Fix common OCR errors
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text
        """
        # Remove form feeds and other control characters
        text = re.sub(r'[\f\r]', '', text)
        
        # Normalize non-breaking spaces
        text = text.replace('\xa0', ' ')
        
        # Fix multiple spaces
        text = re.sub(r' +', ' ', text)
        
        # Fix multiple newlines (but preserve paragraph breaks)
        text = re.sub(r'\n{3,}', '\n\n', text)
        
        # Remove leading/trailing whitespace from each line
        lines = [line.strip() for line in text.split('\n')]
        text = '\n'.join(lines)
        
        # Common OCR fixes
        ocr_fixes = {
            r'\bO\b': '0',  # Letter O mistaken for zero (context-dependent)
            r'—': '-',  # Em dash to hyphen
            r'…': '...',  # Ellipsis to dots
        }
        
        for pattern, replacement in ocr_fixes.items():
            text = re.sub(pattern, replacement, text)
        
        logger.debug(f"Cleaned text: {len(text)} characters")
        return text.strip()


class StructuralAnalyzer:
    """
    Identifies document structure (headers, lists, tables).
    """
    
    def analyze_structure(self, text: str) -> dict:
        """
        Analyze document structure.
        
        Args:
            text: Cleaned text
            
        Returns:
            Dict with structure information
        """
        lines = text.split('\n')
        
        # Detect headers (all caps, short lines)
        headers = []
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped and len(stripped) < 100 and stripped.isupper():
                headers.append((i, stripped))
        
        # Detect list items
        list_items = []
        list_patterns = [r'^\s*[-*•]\s+', r'^\s*\d+\.\s+', r'^\s*[a-z]\)\s+']
        for i, line in enumerate(lines):
            for pattern in list_patterns:
                if re.match(pattern, line):
                    list_items.append(i)
                    break
        
        structure_detected = len(headers) > 0 or len(list_items) > 0
        
        return {
            "structure_detected": structure_detected,
            "header_count": len(headers),
            "list_item_count": len(list_items),
            "total_lines": len(lines),
        }


class PreProcessingLayer:
    """
    Main preprocessing orchestrator.
    
    Coordinates OCR, text extraction, cleaning, and normalization.
    FR1.0: Prepares documents for the Cognitive Rule Engine.
    """
    
    def __init__(self, tesseract_path: Optional[str] = None):
        """
        Initialize preprocessing layer.
        
        Args:
            tesseract_path: Optional path to tesseract executable
        """
        self.ocr_processor = OCRProcessor(tesseract_path)
        self.pdf_extractor = PDFTextExtractor()
        self.text_cleaner = TextCleaner()
        self.structural_analyzer = StructuralAnalyzer()
    
    def process_document(
        self, 
        file_path: Path,
        metadata: DocumentMetadata
    ) -> ProcessedDocument:
        """
        Complete document preprocessing workflow.
        
        Steps:
        1. Extract text (PDF native or OCR)
        2. Clean and normalize text
        3. Analyze structure
        4. Create ProcessedDocument
        
        Args:
            file_path: Path to document file
            metadata: Document metadata
            
        Returns:
            ProcessedDocument instance
        """
        logger.info(f"Preprocessing document {metadata.document_id}")
        
        # Step 1: Extract text based on format
        if metadata.file_format == DocumentFormat.PDF:
            # Try native text extraction first
            try:
                raw_text, page_count = self.pdf_extractor.extract_text(file_path)
                text_quality = 0.95  # Native PDF text is high quality
                
                # Update page count in metadata
                metadata.page_count = page_count
                
                # If extraction yielded very little text, might be scanned PDF
                if len(raw_text.strip()) < 100:
                    logger.warning("PDF appears to be scanned - attempting OCR")
                    raw_text, text_quality = self.ocr_processor.process_pdf_images(file_path)
            
            except Exception as e:
                logger.warning(f"Native PDF extraction failed: {e} - attempting OCR")
                raw_text, text_quality = self.ocr_processor.process_pdf_images(file_path)
        
        else:
            # Image format - use OCR
            raw_text, text_quality = self.ocr_processor.process_image(file_path)
        
        # Step 2: Clean text
        cleaned_text = self.text_cleaner.clean_text(raw_text)
        
        # Step 3: Analyze structure
        structure_info = self.structural_analyzer.analyze_structure(cleaned_text)
        
        # Step 4: Create ProcessedDocument
        processed_doc = ProcessedDocument(
            document_id=metadata.document_id,
            original_metadata=metadata,
            cleaned_text=cleaned_text,
            structure_detected=structure_info["structure_detected"],
            text_quality_score=text_quality,
            segments=[],  # Will be populated by Segmentation Module
        )
        
        logger.info(
            f"Preprocessing complete: {len(cleaned_text)} chars, "
            f"quality={text_quality:.2f}, structure_detected={structure_info['structure_detected']}"
        )
        
        return processed_doc
