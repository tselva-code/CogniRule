"""
Component B: Segmentation Module

Intelligently splits multi-product manuals into product-specific segments.
Implements FR12.0, FR12.1 requirements using NLP-based analysis.
"""

import logging
import hashlib
from typing import List, Tuple, Optional
import re

from cognirule.models.document_models import (
    DocumentSegment,
    LineOfBusiness,
    ProcessedDocument,
)
from cognirule.prompts import PromptManager


logger = logging.getLogger(__name__)


class ProductClassifier:
    """
    Identifies insurance line of business from text content.
    """
    
    # Keywords associated with each line of business
    LOB_KEYWORDS = {
        LineOfBusiness.COMMERCIAL_AUTO: [
            "commercial vehicle", "fleet", "driver", "automobile", "vehicle", 
            "collision", "comprehensive", "liability", "auto"
        ],
        LineOfBusiness.GENERAL_LIABILITY: [
            "general liability", "GL", "bodily injury", "property damage", 
            "occurrence", "claims-made", "aggregate"
        ],
        LineOfBusiness.PROPERTY: [
            "property", "building", "contents", "fire", "windstorm", "earthquake",
            "replacement cost", "actual cash value", "dwelling"
        ],
        LineOfBusiness.WORKERS_COMP: [
            "workers compensation", "workers comp", "WC", "employee injury",
            "occupational", "workplace injury"
        ],
        LineOfBusiness.PROFESSIONAL_LIABILITY: [
            "professional liability", "errors and omissions", "E&O", "malpractice",
            "professional services"
        ],
        LineOfBusiness.UMBRELLA: [
            "umbrella", "excess liability", "underlying limits", "excess coverage"
        ],
    }
    
    def __init__(self, prompt_manager: Optional[PromptManager] = None):
        """
        Initialize classifier.
        
        Args:
            prompt_manager: Optional PromptManager for LLM-based classification
        """
        self.prompt_manager = prompt_manager or PromptManager()
    
    def classify_keyword_based(self, text: str) -> Tuple[LineOfBusiness, float]:
        """
        Classify using keyword matching (fast, rule-based).
        
        Args:
            text: Text snippet to classify
            
        Returns:
            tuple: (predicted_lob, confidence_score)
        """
        text_lower = text.lower()
        scores = {}
        
        for lob, keywords in self.LOB_KEYWORDS.items():
            # Count keyword matches
            matches = sum(1 for keyword in keywords if keyword in text_lower)
            scores[lob] = matches / len(keywords) if keywords else 0.0
        
        if not scores or max(scores.values()) == 0:
            return LineOfBusiness.OTHER, 0.0
        
        best_lob = max(scores, key=scores.get)
        confidence = scores[best_lob]
        
        return best_lob, confidence
    
    def classify(self, text: str, use_llm: bool = False) -> Tuple[LineOfBusiness, float]:
        """
        Classify text to determine line of business.
        
        Args:
            text: Text to classify
            use_llm: Whether to use LLM-based classification (slower but more accurate)
            
        Returns:
            tuple: (line_of_business, confidence)
        """
        # For now, use keyword-based classification
        # In production, could use LLM for ambiguous cases
        lob, confidence = self.classify_keyword_based(text)
        
        logger.debug(f"Classified text as {lob} with confidence {confidence:.2f}")
        return lob, confidence


class SectionExtractor:
    """
    Detects logical section boundaries in documents.
    """
    
    # Patterns indicating section breaks
    SECTION_PATTERNS = [
        r"^#+\s+(.+)$",  # Markdown headers
        r"^([A-Z\s]+)$",  # All caps headings
        r"^\d+\.\s+([A-Z].+)$",  # Numbered sections
        r"^Section\s+\d+:?\s+(.+)$",  # "Section N: Title"
        r"^Part\s+[A-Z\d]+:?\s+(.+)$",  # "Part A: Title"
    ]
    
    def detect_boundaries(self, text: str) -> List[Tuple[int, str]]:
        """
        Detect section boundaries based on structural clues.
        
        Args:
            text: Full document text
            
        Returns:
            List of (position, section_title) tuples
        """
        boundaries = []
        lines = text.split('\n')
        position = 0
        
        for line in lines:
            line_stripped = line.strip()
            
            # Check each pattern
            for pattern in self.SECTION_PATTERNS:
                match = re.match(pattern, line_stripped)
                if match:
                    title = match.group(1) if match.groups() else line_stripped
                    boundaries.append((position, title))
                    break
            
            position += len(line) + 1  # +1 for newline
        
        logger.info(f"Detected {len(boundaries)} section boundaries")
        return boundaries
    
    def extract_sections(self, text: str, boundaries: List[Tuple[int, str]]) -> List[Tuple[int, int, str]]:
        """
        Extract text sections based on boundaries.
        
        Args:
            text: Full document text
            boundaries: List of (position, title) tuples
            
        Returns:
            List of (start_pos, end_pos, title) tuples
        """
        sections = []
        
        for i, (start, title) in enumerate(boundaries):
            # End is the start of next section, or end of document
            end = boundaries[i + 1][0] if i + 1 < len(boundaries) else len(text)
            sections.append((start, end, title))
        
        return sections


class DocumentSegmenter:
    """
    Main segmentation orchestrator.
    
    Uses NLP and structural analysis to split multi-product manuals
    into product-specific segments.
    
    FR12.0, FR12.1: Intelligent document segmentation.
    """
    
    def __init__(self, prompt_manager: Optional[PromptManager] = None):
        """
        Initialize segmenter.
        
        Args:
            prompt_manager: Optional PromptManager for LLM-based operations
        """
        self.classifier = ProductClassifier(prompt_manager)
        self.section_extractor = SectionExtractor()
        self.prompt_manager = prompt_manager or PromptManager()
    
    def segment_document(self, processed_doc: ProcessedDocument) -> List[DocumentSegment]:
        """
        Segment a processed document into product-specific segments.
        
        Args:
            processed_doc: Document after preprocessing
            
        Returns:
            List of DocumentSegment instances
        """
        logger.info(f"Segmenting document {processed_doc.document_id}")
        
        text = processed_doc.cleaned_text
        
        # Step 1: Detect section boundaries
        boundaries = self.section_extractor.detect_boundaries(text)
        
        if not boundaries:
            # No clear structure detected, treat entire document as one segment
            logger.warning(f"No section boundaries detected in {processed_doc.document_id}")
            return [self._create_segment(
                processed_doc,
                0,
                len(text),
                processed_doc.original_metadata.line_of_business,
                title=None,
                confidence=0.5
            )]
        
        # Step 2: Extract sections
        sections = self.section_extractor.extract_sections(text, boundaries)
        
        # Step 3: Classify each section and create segments
        segments = []
        for i, (start, end, title) in enumerate(sections):
            section_text = text[start:end]
            
            # Classify this section
            lob, confidence = self.classifier.classify(section_text)
            
            segment = self._create_segment(
                processed_doc,
                start,
                end,
                lob,
                title=title,
                confidence=confidence,
                segment_index=i
            )
            segments.append(segment)
        
        logger.info(f"Created {len(segments)} segments for document {processed_doc.document_id}")
        return segments
    
    def _create_segment(
        self,
        processed_doc: ProcessedDocument,
        start_char: int,
        end_char: int,
        lob: LineOfBusiness,
        title: Optional[str] = None,
        confidence: float = 1.0,
        segment_index: int = 0
    ) -> DocumentSegment:
        """
        Create a DocumentSegment instance.
        
        Args:
            processed_doc: Parent processed document
            start_char: Start character position
            end_char: End character position
            lob: Classified line of business
            title: Segmenttitle
            confidence: Classification confidence
            segment_index: Segment number
            
        Returns:
            DocumentSegment instance
        """
        content = processed_doc.cleaned_text[start_char:end_char]
        
        # Generate unique segment ID
        segment_id = f"{processed_doc.document_id}_SEG_{segment_index:03d}"
        
        return DocumentSegment(
            segment_id=segment_id,
            document_id=processed_doc.document_id,
            line_of_business=lob,
            title=title,
            content=content,
            start_char=start_char,
            end_char=end_char,
            confidence_score=confidence,
        )
