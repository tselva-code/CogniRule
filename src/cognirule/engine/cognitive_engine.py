"""
Component D: Cognitive Rule Engine (CRE)

The core LLM/GenAI component that interprets semantic meaning and generates rule logic.
Implements FR2.0, FR3.0, FR7.1, FR7.2 requirements with GRCS calculation.
"""

import json
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime

from cognirule.models.rule_models import (
    Rule,
    Condition,
    Action,
    ComponentScores,
    RuleMetadata,
    RuleType,
    ApprovalStatus,
)
from cognirule.models.document_models import DocumentSegment
from cognirule.prompts import PromptManager


logger = logging.getLogger(__name__)


class LLMProvider:
    """
    Abstraction layer for different LLM backends.
    
    Supports OpenAI GPT-4, Azure OpenAI, Anthropic Claude, etc.
    """
    
    def __init__(
        self,
        provider: str = "openai",
        api_key: Optional[str] = None,
        model: str = "gpt-4",
        **kwargs
    ):
        """
        Initialize LLM provider.
        
        Args:
            provider: Provider name ('openai', 'azure', 'anthropic')
            api_key: API key for the provider
            model: Model name/ID
            **kwargs: Additional provider-specific configuration
        """
        self.provider = provider
        self.model = model
        self.kwargs = kwargs
        
        if provider == "openai":
            try:
                import openai
                self.client = openai.OpenAI(api_key=api_key)
                self.available = True
            except ImportError:
                logger.warning("OpenAI library not available")
                self.client = None
                self.available = False
        else:
            raise ValueError(f"Provider '{provider}' not yet implemented")
    
    def generate(
        self, 
        prompt: str, 
        temperature: float = 0.1,
        max_tokens: int = 2000,
        json_mode: bool = True
    ) -> str:
        """
        Generate completion from LLM.
        
        Args:
            prompt: Input prompt
            temperature: Sampling temperature (0.0 = deterministic)
            max_tokens: Maximum tokens to generate
            json_mode: Force JSON output format
            
        Returns:
            Generated text
        """
        if not self.available:
            raise RuntimeError("LLM provider not available")
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"} if json_mode else {"type": "text"},
            )
            
            return response.choices[0].message.content
        
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")
            raise


class ConfidenceScorer:
    """
    Calculates Global Rule Confidence Score (GRCS) and component scores.
    
    FR7.1: GRCS = (0.4 × S_Logic) + (0.4 × S_Syntax) + (0.2 × S_Trace)
    FR7.2: Provides component-level score breakdown
    """
    
    def __init__(self, llm_provider: LLMProvider, prompt_manager: PromptManager):
        """
        Initialize confidence scorer.
        
        Args:
            llm_provider: LLM provider for scoring
            prompt_manager: Prompt manager for scoring prompts
        """
        self.llm = llm_provider
        self.prompt_manager = prompt_manager
    
    def calculate_logic_score(
        self,
        source_text: str,
        extracted_conditions: List[Condition]
    ) -> Tuple[float, str]:
        """
        Calculate S_Logic: confidence in operator and Boolean nesting accuracy.
        
        Args:
            source_text: Original text
            extracted_conditions: Extracted condition list
            
        Returns:
            tuple: (logic_score, reasoning)
        """
        prompt_renderer = self.prompt_manager.get_renderer("logic_confidence")
        
        conditions_json = json.dumps(
            [c.model_dump() for c in extracted_conditions],
            indent=2
        )
        
        prompt = prompt_renderer.render(
            source_text=source_text,
            extracted_conditions=conditions_json
        )
        
        try:
            response = self.llm.generate(prompt, temperature=0.0)
            result = json.loads(response)
            
            score = float(result.get("logic_score", 0.0))
            reasoning = result.get("reasoning", "")
            
            # Clamp to [0, 1]
            score = max(0.0, min(1.0, score))
            
            logger.debug(f"Logic score: {score:.3f} - {reasoning}")
            return score, reasoning
        
        except Exception as e:
            logger.error(f"Logic scoring failed: {e}")
            return 0.5, f"Scoring error: {str(e)}"
    
    def calculate_syntax_score(
        self,
        source_text: str,
        extracted_values: Dict[str, Any]
    ) -> Tuple[float, str]:
        """
        Calculate S_Syntax: confidence in threshold value extraction.
        
        Args:
            source_text: Original text
            extracted_values: Dict of extracted values
            
        Returns:
            tuple: (syntax_score, reasoning)
        """
        prompt_renderer = self.prompt_manager.get_renderer("syntax_confidence")
        
        values_json = json.dumps(extracted_values, indent=2)
        
        prompt = prompt_renderer.render(
            source_text=source_text,
            extracted_values=values_json
        )
        
        try:
            response = self.llm.generate(prompt, temperature=0.0)
            result = json.loads(response)
            
            score = float(result.get("syntax_score", 0.0))
            reasoning = result.get("reasoning", "")
            
            score = max(0.0, min(1.0, score))
            
            logger.debug(f"Syntax score: {score:.3f} - {reasoning}")
            return score, reasoning
        
        except Exception as e:
            logger.error(f"Syntax scoring failed: {e}")
            return 0.5, f"Scoring error: {str(e)}"
    
    def calculate_trace_score(self, source_text: str) -> Tuple[float, str]:
        """
        Calculate S_Trace: source text clarity rating.
        
        Args:
            source_text: Original text
            
        Returns:
            tuple: (trace_score, reasoning)
        """
        prompt_renderer = self.prompt_manager.get_renderer("trace_confidence")
        
        prompt = prompt_renderer.render(source_text=source_text)
        
        try:
            response = self.llm.generate(prompt, temperature=0.0)
            result = json.loads(response)
            
            score = float(result.get("trace_score", 0.0))
            reasoning = result.get("reasoning", "")
            
            score = max(0.0, min(1.0, score))
            
            logger.debug(f"Trace score: {score:.3f} - {reasoning}")
            return score, reasoning
        
        except Exception as e:
            logger.error(f"Trace scoring failed: {e}")
            return 0.5, f"Scoring error: {str(e)}"
    
    def calculate_grcs(
        self,
        source_text: str,
        extracted_conditions: List[Condition],
        extracted_values: Dict[str, Any]
    ) -> ComponentScores:
        """
        Calculate complete GRCS with all component scores.
        
        FR7.1: GRCS = (0.4 × S_Logic) + (0.4 × S_Syntax) + (0.2 × S_Trace)
        
        Args:
            source_text: Original text
            extracted_conditions: Extracted conditions
            extracted_values: Extracted threshold values
            
        Returns:
            ComponentScores with all scores calculated
        """
        logger.info("Calculating GRCS component scores")
        
        # Calculate each component
        logic_score, logic_reasoning = self.calculate_logic_score(source_text, extracted_conditions)
        syntax_score, syntax_reasoning = self.calculate_syntax_score(source_text, extracted_values)
        trace_score, trace_reasoning = self.calculate_trace_score(source_text)
        
        component_scores = ComponentScores(
            logic_score=logic_score,
            syntax_score=syntax_score,
            trace_score=trace_score,
        )
        
        grcs = component_scores.calculate_grcs()
        
        logger.info(
            f"GRCS calculated: {grcs:.3f} "
            f"(Logic={logic_score:.3f}, Syntax={syntax_score:.3f}, Trace={trace_score:.3f})"
        )
        
        return component_scores


class RuleGenerator:
    """
    Converts semantic understanding to structured JSON rules.
    """
    
    def __init__(self, llm_provider: LLMProvider, prompt_manager: PromptManager):
        """
        Initialize rule generator.
        
        Args:
            llm_provider: LLM provider
            prompt_manager: Prompt manager
        """
        self.llm = llm_provider
        self.prompt_manager = prompt_manager
    
    def extract_rule(self, segment: DocumentSegment) -> Dict[str, Any]:
        """
        Extract rule from a document segment.
        
        Args:
            segment: Document segment to process
            
        Returns:
            Dict with extracted rule components
        """
        prompt_renderer = self.prompt_manager.get_renderer("rule_extraction")
        
        prompt = prompt_renderer.render(
            source_text=segment.content,
            line_of_business=segment.line_of_business.value
        )
        
        try:
            response = self.llm.generate(prompt, temperature=0.1)
            rule_data = json.loads(response)
            
            logger.info(f"Extracted rule from segment {segment.segment_id}")
            return rule_data
        
        except Exception as e:
            logger.error(f"Rule extraction failed: {e}")
            raise
    
    def parse_conditions(self, conditions_data: List[Dict]) -> List[Condition]:
        """
        Parse conditions from extracted data.
        
        Args:
            conditions_data: List of condition dicts from LLM
            
        Returns:
            List of Condition instances
        """
        conditions = []
        for cond_data in conditions_data:
            condition = Condition(**cond_data)
            conditions.append(condition)
        
        return conditions
    
    def parse_action(self, action_data: Dict) -> Action:
        """
        Parse action from extracted data.
        
        Args:
            action_data: Action dict from LLM
            
        Returns:
            Action instance
        """
        return Action(**action_data)


class CognitiveRuleEngine:
    """
    Main Cognitive Rule Engine orchestrator.
    
    Implements FR2.0, FR3.0, FR7.1, FR7.2:
    - Semantic interpretation using LLM
    - Rule logic generation
    - GRCS calculation
    - JSON schema generation
    """
    
    def __init__(
        self,
        llm_provider: Optional[LLMProvider] = None,
        prompt_manager: Optional[PromptManager] = None,
        model_version: str = "1.0.0"
    ):
        """
        Initialize Cognitive Rule Engine.
        
        Args:
            llm_provider: Optional LLM provider (creates default if None)
            prompt_manager: Optional prompt manager
            model_version: Model version for tracking
        """
        self.llm = llm_provider
        self.prompt_manager = prompt_manager or PromptManager()
        self.model_version = model_version
        
        if self.llm:
            self.confidence_scorer = ConfidenceScorer(self.llm, self.prompt_manager)
            self.rule_generator = RuleGenerator(self.llm, self.prompt_manager)
    
    def process_segment(
        self,
        segment: DocumentSegment,
        confidence_threshold: float = 0.85
    ) -> Rule:
        """
        Process a document segment and generate a rule.
        
        Complete workflow:
        1. Extract rule components (conditions, action)
        2. Calculate confidence scores
        3. Generate Rule with metadata
        
        Args:
            segment: Document segment
            confidence_threshold: GRCS threshold for approval
            
        Returns:
            Rule instance with full metadata
        """
        logger.info(f"Processing segment {segment.segment_id}")
        
        if not self.llm:
            raise RuntimeError("LLM provider not configured")
        
        # Step 1: Extract rule components
        rule_data = self.rule_generator.extract_rule(segment)
        
        conditions = self.rule_generator.parse_conditions(rule_data.get("conditions", []))
        action = self.rule_generator.parse_action(rule_data.get("action", {}))
        source_text = rule_data.get("source_text", segment.content[:500])
        rule_type = RuleType(rule_data.get("rule_type", "Eligibility"))
        
        # Step 2: Calculate confidence scores
        extracted_values = {
            cond.field: cond.value for cond in conditions
        }
        
        component_scores = self.confidence_scorer.calculate_grcs(
            source_text=source_text,
            extracted_conditions=conditions,
            extracted_values=extracted_values
        )
        
        grcs = component_scores.calculate_grcs()
        
        # Step 3: Create Rule with metadata
        rule_id = f"R_{segment.line_of_business.value.replace(' ', '_')[:3].upper()}_{segment.segment_id[-6:]}"
        
        metadata = RuleMetadata(
            global_confidence_score=grcs,
            approval_status=ApprovalStatus.PENDING_REVIEW,
            component_scores=component_scores,
            created_at=datetime.utcnow(),
            model_version=self.model_version,
        )
        
        rule = Rule(
            rule_id=rule_id,
            line_of_business=segment.line_of_business.value,
            rule_type=rule_type,
            conditions=conditions,
            action=action,
            source_text=source_text,
            source_page=segment.start_page,
            source_document_id=segment.document_id,
            metadata=metadata,
        )
        
        logger.info(
            f"Generated rule {rule_id} with GRCS={grcs:.3f} "
            f"(requires_review={rule.needs_human_review(confidence_threshold)})"
        )
        
        # Record prompt usage metrics
        self.prompt_manager.record_prompt_usage(
            prompt_name="rule_extraction",
            version="1.0.0",
            confidence_score=grcs,
            required_hitl=rule.needs_human_review(confidence_threshold)
        )
        
        return rule
