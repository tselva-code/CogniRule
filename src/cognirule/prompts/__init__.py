"""
Prompt Template Management

Centralized repository for all LLM prompts used in CogniRule.
Prompts are externalized for easy maintenance, versioning, and A/B testing.
"""

from .prompt_templates import (
    PromptTemplate,
    RULE_EXTRACTION_PROMPT,
    CONDITION_PARSING_PROMPT,
    ACTION_EXTRACTION_PROMPT,
    LOGIC_CONFIDENCE_PROMPT,
    SYNTAX_CONFIDENCE_PROMPT,
    TRACE_CONFIDENCE_PROMPT,
    PRODUCT_CLASSIFICATION_PROMPT,
    SECTION_BOUNDARY_PROMPT,
    BIAS_DETECTION_PROMPT,
    CONFLICT_DETECTION_PROMPT,
)

from .prompt_manager import PromptManager, PromptRenderer, PromptMetrics

__all__ = [
    "PromptTemplate",
    "PromptManager",
    "PromptRenderer",
    "PromptMetrics",
    # Individual prompts
    "RULE_EXTRACTION_PROMPT",
    "CONDITION_PARSING_PROMPT",
    "ACTION_EXTRACTION_PROMPT",
    "LOGIC_CONFIDENCE_PROMPT",
    "SYNTAX_CONFIDENCE_PROMPT",
    "TRACE_CONFIDENCE_PROMPT",
    "PRODUCT_CLASSIFICATION_PROMPT",
    "SECTION_BOUNDARY_PROMPT",
    "BIAS_DETECTION_PROMPT",
    "CONFLICT_DETECTION_PROMPT",
]
