"""
Prompt Templates

Centralized LLM prompt repository with version control.
All prompts externalized for maintainability and easy iteration.
"""

from typing import List, Dict, Any
from pydantic import BaseModel, Field


class PromptTemplate(BaseModel):
    """
    Base class for versioned prompt templates.
    
    Supports parameterized prompts with validation.
    """
    name: str = Field(..., description="Unique prompt identifier")
    version: str = Field(..., description="Semantic version (e.g., 1.0.0)")
    template: str = Field(..., description="Prompt template with {parameter} placeholders")
    parameters: List[str] = Field(..., description="Required parameter names")
    description: str = Field("", description="What this prompt does")
    
    def render(self, **kwargs) -> str:
        """
        Render template with provided parameters.
        
        Args:
            **kwargs: Parameter values matching self.parameters
            
        Returns:
            str: Rendered prompt
            
        Raises:
            ValueError: If required parameters are missing
        """
        # Validate all required parameters are provided
        missing = set(self.parameters) - set(kwargs.keys())
        if missing:
            raise ValueError(f"Missing required parameters: {missing}")
        
        return self.template.format(**kwargs)
    
    class Config:
        frozen = True  # Immutable for version control


# ============================================================================
# RULE EXTRACTION PROMPTS
# ============================================================================

RULE_EXTRACTION_PROMPT = PromptTemplate(
    name="rule_extraction",
    version="1.0.0",
    parameters=["source_text", "line_of_business"],
    description="Main prompt for extracting structured rule logic from underwriting guide text",
    template="""You are an expert underwriting rule analyst specializing in {line_of_business} insurance.

Your task is to extract rule logic from underwriting guideline text and convert it to structured JSON format.

SOURCE TEXT:
{source_text}

EXTRACTION REQUIREMENTS:
1. **Conditions (IF clauses)**:
   - Identify all conditional logic with precise comparison operators (>, <, >=, <=, ==, !=)
   - Parse nested Boolean logic (AND, OR, NOT) accurately
   - Extract exact threshold values (ages, dollar amounts, percentages)
   - Maintain the original logical structure

2. **Actions (THEN clauses)**:
   - Identify the outcome action (Approve, Decline, Refer, Apply_Rate, etc.)
   - Extract all action parameters
   - Capture any explanatory text

3. **Auditability**:
   - Preserve the EXACT source text quote (verbatim)
   - Note any ambiguities or uncertainties

OUTPUT FORMAT:
Return ONLY a valid JSON object matching this exact schema:

{{
  "conditions": [
    {{
      "field": "field_name",
      "operator": ">=",
      "value": 25,
      "logical_operator": "AND"
    }}
  ],
  "action": {{
    "action_type": "Approve",
    "parameters": {{}},
    "message": "descriptive message"
  }},
  "source_text": "exact verbatim quote from the source",
  "rule_type": "Eligibility|Pricing|Coverage|Referral|Underwriting"
}}

CRITICAL: Be extremely precise with operators and values. If you're uncertain about any element, include a note in the action.message field.
"""
)


CONDITION_PARSING_PROMPT = PromptTemplate(
    name="condition_parsing",
    version="1.0.0",
    parameters=["condition_text"],
    description="Specialized prompt for parsing complex nested conditions",
    template="""Parse the following complex conditional logic into structured format:

CONDITION TEXT:
{condition_text}

Extract:
1. Individual conditions (field, operator, value)
2. Logical connectors (AND, OR, NOT)
3. Nesting structure (parentheses indicate precedence)

Return a JSON array of condition objects with proper nesting.
"""
)


ACTION_EXTRACTION_PROMPT = PromptTemplate(
    name="action_extraction",
    version="1.0.0",
    parameters=["action_text"],
    description="Extracts THEN clause actions and parameters",
    template="""Extract the action directive from this text:

ACTION TEXT:
{action_text}

Identify:
1. Action type (Approve, Decline, Refer, Apply_Rate, Apply_Surcharge, Apply_Discount, Require_Endorsement)
2. Any parameters (e.g., rate multiplier, surcharge amount, referral reason)
3. Explanatory message

Return JSON: {{"action_type": "...", "parameters": {{}}, "message": "..."}}
"""
)


# ============================================================================
# CONFIDENCE SCORING PROMPTS
# ============================================================================

LOGIC_CONFIDENCE_PROMPT = PromptTemplate(
    name="logic_confidence",
    version="1.0.0",
    parameters=["source_text", "extracted_conditions"],
    description="Evaluates S_Logic: confidence in operator and Boolean nesting accuracy",
    template="""Evaluate the LOGIC ACCURACY of the extracted rule conditions.

SOURCE TEXT:
{source_text}

EXTRACTED CONDITIONS:
{extracted_conditions}

Rate your confidence (0.0 to 1.0) that:
1. Comparison operators (>, <, >=, <=, ==) correctly reflect the source intent
2. Boolean logic (AND, OR, NOT) is accurately represented
3. Nested condition structure matches the original meaning

Consider:
- Clear vs. ambiguous operator language in source ("at least" = >=, "exceeds" = >)
- Explicit vs. implicit Boolean connectors
- Complexity of nesting

Return ONLY a JSON object:
{{
  "logic_score": 0.95,
  "reasoning": "Operators clearly stated. Boolean logic explicit with 'and'/'or'. No ambiguity."
}}
"""
)


SYNTAX_CONFIDENCE_PROMPT = PromptTemplate(
    name="syntax_confidence",
    version="1.0.0",
    parameters=["source_text", "extracted_values"],
    description="Evaluates S_Syntax: confidence in threshold value extraction",
    template="""Evaluate the VALUE EXTRACTION ACCURACY from the source text.

SOURCE TEXT:
{source_text}

EXTRACTED VALUES:
{extracted_values}

Rate your confidence (0.0 to 1.0) that:
1. Numeric thresholds are extracted correctly (ages, amounts, percentages)
2. Units are interpreted properly (thousands vs. millions, percentages vs. decimals)
3. No values were missed or misread

Consider:
- Clarity of numeric formatting in source
- Potential OCR errors
- Ambiguous units or scales

Return ONLY a JSON object:
{{
  "syntax_score": 0.92,
  "reasoning": "All values clearly stated. Minor uncertainty about whether $500k means exactly $500,000 or a range."
}}
"""
)


TRACE_CONFIDENCE_PROMPT = PromptTemplate(
    name="trace_confidence",
    version="1.0.0",
    parameters=["source_text"],
    description="Evaluates S_Trace: source text clarity rating (inverse of ambiguity)",
    template="""Evaluate the CLARITY and INTERPRETABILITY of the source text.

SOURCE TEXT:
{source_text}

Rate (0.0 to 1.0) how clear and unambiguous this text is for rule extraction:

HIGH CLARITY (0.8-1.0):
- Precise language with explicit operators
- Clear structure with obvious IF-THEN format
- Well-defined terms and values

MEDIUM CLARITY (0.5-0.7):
- Some vague language requiring interpretation
- Implicit logic requiring inference
- Minor ambiguities

LOW CLARITY (0.0-0.4):
- Highly ambiguous or contradictory language
- No clear conditional structure
- Missing critical information

Return ONLY a JSON object:
{{
  "trace_score": 0.85,
  "reasoning": "Text is well-structured with explicit conditions. Minor ambiguity in one term."
}}
"""
)


# ============================================================================
# SEGMENTATION PROMPTS
# ============================================================================

PRODUCT_CLASSIFICATION_PROMPT = PromptTemplate(
    name="product_classification",
    version="1.0.0",
    parameters=["text_snippet"],
    description="Identifies insurance line of business from text",
    template="""Classify the insurance line of business for this text snippet:

TEXT:
{text_snippet}

Possible categories:
- Commercial Auto
- General Liability
- Property
- Workers Compensation
- Professional Liability
- Umbrella
- Other

Return ONLY a JSON object:
{{
  "line_of_business": "Commercial Auto",
  "confidence": 0.95,
  "indicators": ["mentions commercial vehicles", "driver qualifications", "fleet requirements"]
}}
"""
)


SECTION_BOUNDARY_PROMPT = PromptTemplate(
    name="section_boundary",
    version="1.0.0",
    parameters=["document_text", "current_position"],
    description="Detects logical section breaks in documents",
    template="""Analyze this document to identify section boundaries.

DOCUMENT TEXT:
{document_text}

CURRENT POSITION: Character {current_position}

Identify:
1. Is there a section break near this position?
2. What type of break? (Major heading, product change, topic shift)
3. What is the new section about?

Return ONLY a JSON object:
{{
  "is_boundary": true,
  "boundary_position": 1250,
  "boundary_type": "Product Change",
  "new_section_title": "General Liability Requirements",
  "confidence": 0.90
}}
"""
)


# ============================================================================
# GOVERNANCE PROMPTS
# ============================================================================

BIAS_DETECTION_PROMPT = PromptTemplate(
    name="bias_detection",
    version="1.0.0",
    parameters=["source_text"],
    description="Flags prohibited rating factors and discriminatory language (FR10.2)",
    template="""Analyze this underwriting text for potential bias or prohibited rating factors.

SOURCE TEXT:
{source_text}

Prohibited rating factors include:
- Race or ethnicity
- Religion
- Gender or sexual orientation
- National origin
- Disability (unless actuarially justified)
- Age discrimination (beyond actuarially justified ranges)

Check for:
1. Direct references to protected classes
2. Proxy variables that may correlate with protected classes
3. Language that could indicate discriminatory intent

Return ONLY a JSON array:
[
  {{
    "bias_detected": false,
    "confidence": 0.85,
    "category": "None",
    "flagged_terms": [],
    "reasoning": "Text focuses on legitimate risk factors only."
  }}
]

If bias is detected:
[
  {{
    "bias_detected": true,
    "confidence": 0.90,
    "category": "Gender",
    "flagged_terms": ["male drivers", "female applicants"],
    "reasoning": "Text differentiates treatment based on gender without actuarial justification.",
    "context": "surrounding sentence for review"
  }}
]
"""
)


CONFLICT_DETECTION_PROMPT = PromptTemplate(
    name="conflict_detection",
    version="1.0.0",
    parameters=["rule1_json", "rule2_json"],
    description="Identifies contradictory or conflicting rules",
    template="""Analyze these two rules for potential conflicts:

RULE 1:
{rule1_json}

RULE 2:
{rule2_json}

Check for:
1. **Contradictory**: Same situation produces opposite outcomes
2. **Overlapping**: Condition ranges overlap causing ambiguity
3. **Ambiguous Precedence**: Unclear which rule takes priority

Return ONLY a JSON object:
{{
  "conflict_detected": false,
  "conflict_type": "None",
  "severity": "None",
  "description": "",
  "recommendation": ""
}}

If conflict detected:
{{
  "conflict_detected": true,
  "conflict_type": "Contradictory",
  "severity": "High",
  "description": "Rule 1 approves drivers >= 25, Rule 2 requires >= 30 for same product",
  "recommendation": "Clarify minimum age requirement or specify rule precedence"
}}
"""
)


# ============================================================================
# PROMPT REGISTRY
# ============================================================================

PROMPT_REGISTRY: Dict[str, PromptTemplate] = {
    "rule_extraction": RULE_EXTRACTION_PROMPT,
    "condition_parsing": CONDITION_PARSING_PROMPT,
    "action_extraction": ACTION_EXTRACTION_PROMPT,
    "logic_confidence": LOGIC_CONFIDENCE_PROMPT,
    "syntax_confidence": SYNTAX_CONFIDENCE_PROMPT,
    "trace_confidence": TRACE_CONFIDENCE_PROMPT,
    "product_classification": PRODUCT_CLASSIFICATION_PROMPT,
    "section_boundary": SECTION_BOUNDARY_PROMPT,
    "bias_detection": BIAS_DETECTION_PROMPT,
    "conflict_detection": CONFLICT_DETECTION_PROMPT,
}


def get_prompt(name: str, version: str = None) -> PromptTemplate:
    """
    Retrieve a prompt template by name.
    
    Args:
        name: Prompt name (e.g., 'rule_extraction')
        version: Specific version (future enhancement for A/B testing)
        
    Returns:
        PromptTemplate instance
        
    Raises:
        KeyError: If prompt name not found
    """
    if name not in PROMPT_REGISTRY:
        raise KeyError(f"Prompt '{name}' not found in registry")
    
    # For now, return the default version
    # Future: support version selection from a database
    return PROMPT_REGISTRY[name]
