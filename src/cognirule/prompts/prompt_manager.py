"""
Prompt Management System

Handles prompt versioning, rendering, A/B testing, and performance tracking.
"""

import json
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime
from collections import defaultdict

from .prompt_templates import PromptTemplate, get_prompt


logger = logging.getLogger(__name__)


class PromptRenderer:
    """
    Safely renders prompt templates with parameter validation.
    """
    
    def __init__(self, prompt: PromptTemplate):
        """
        Initialize renderer with a prompt template.
        
        Args:
            prompt: PromptTemplate instance
        """
        self.prompt = prompt
    
    def render(self, **kwargs) -> str:
        """
        Render the prompt with provided parameters.
        
        Args:
            **kwargs: Parameter values
            
        Returns:
            str: Rendered prompt text
            
        Raises:
            ValueError: If required parameters are missing
        """
        try:
            rendered = self.prompt.render(**kwargs)
            logger.debug(
                f"Rendered prompt '{self.prompt.name}' v{self.prompt.version} "
                f"with {len(kwargs)} parameters"
            )
            return rendered
        except ValueError as e:
            logger.error(f"Failed to render prompt '{self.prompt.name}': {e}")
            raise
    
    def validate_parameters(self, **kwargs) -> tuple[bool, List[str]]:
        """
        Validate parameters without rendering.
        
        Args:
            **kwargs: Parameter values to validate
            
        Returns:
            tuple: (is_valid, list of missing parameters)
        """
        missing = set(self.prompt.parameters) - set(kwargs.keys())
        return len(missing) == 0, list(missing)


class PromptMetrics:
    """
    Tracks performance metrics for prompt versions.
    
    Enables A/B testing and optimization by measuring:
    - Average confidence scores produced
    - HITL review frequency
    - Error rates
    - Performance over time
    """
    
    def __init__(self):
        """Initialize metrics storage"""
        self.metrics: Dict[str, Dict[str, Any]] = defaultdict(lambda: {
            "total_uses": 0,
            "avg_confidence": 0.0,
            "hitl_rate": 0.0,
            "error_count": 0,
            "last_used": None,
            "confidence_scores": []
        })
    
    def record_usage(
        self, 
        prompt_name: str, 
        version: str,
        confidence_score: Optional[float] = None,
        required_hitl: bool = False,
        error_occurred: bool = False
    ):
        """
        Record a prompt usage with outcomes.
        
        Args:
            prompt_name: Name of the prompt used
            version: Version used
            confidence_score: Resulting confidence score if applicable
            required_hitl: Whether output required human review
            error_occurred: Whether an error occurred
        """
        key = f"{prompt_name}:{version}"
        m = self.metrics[key]
        
        m["total_uses"] += 1
        m["last_used"] = datetime.utcnow()
        
        if confidence_score is not None:
            m["confidence_scores"].append(confidence_score)
            m["avg_confidence"] = sum(m["confidence_scores"]) / len(m["confidence_scores"])
        
        if required_hitl:
            # Update HITL rate
            total_with_conf = len(m["confidence_scores"])
            hitl_count = sum(1 for score in m["confidence_scores"] if score < 0.85)
            m["hitl_rate"] = hitl_count / total_with_conf if total_with_conf > 0 else 0.0
        
        if error_occurred:
            m["error_count"] += 1
        
        logger.info(
            f"Recorded usage for {key}: "
            f"uses={m['total_uses']}, avg_conf={m['avg_confidence']:.3f}, "
            f"hitl_rate={m['hitl_rate']:.1%}"
        )
    
    def get_metrics(self, prompt_name: str, version: str) -> Dict[str, Any]:
        """
        Retrieve metrics for a specific prompt version.
        
        Args:
            prompt_name: Prompt name
            version: Prompt version
            
        Returns:
            Dict with metrics
        """
        key = f"{prompt_name}:{version}"
        return dict(self.metrics[key])
    
    def compare_versions(self, prompt_name: str, versions: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Compare metrics across multiple versions for A/B testing.
        
        Args:
            prompt_name: Prompt name
            versions: List of versions to compare
            
        Returns:
            Dict mapping version to metrics
        """
        comparison = {}
        for version in versions:
            key = f"{prompt_name}:{version}"
            comparison[version] = self.get_metrics(prompt_name, version)
        
        logger.info(f"Compared {len(versions)} versions of '{prompt_name}'")
        return comparison
    
    def export_metrics(self) -> str:
        """
        Export all metrics as JSON.
        
        Returns:
            JSON string of all metrics
        """
        # Convert defaultdict to regular dict and handle datetime serialization
        export_data = {}
        for key, value in self.metrics.items():
            export_data[key] = dict(value)
            if value["last_used"]:
                export_data[key]["last_used"] = value["last_used"].isoformat()
        
        return json.dumps(export_data, indent=2)


class PromptManager:
    """
    Central manager for loading and versioning prompts.
    
    Supports:
    - Prompt loading by name and version
    - A/B testing with multiple versions
    - Performance-based prompt selection
    """
    
    def __init__(self):
        """Initialize prompt manager"""
        self.metrics = PromptMetrics()
        self._ab_tests: Dict[str, List[str]] = {}  # prompt_name -> [versions]
    
    def get_renderer(self, name: str, version: Optional[str] = None) -> PromptRenderer:
        """
        Get a renderer for a specific prompt.
        
        Args:
            name: Prompt name
            version: Optional specific version
            
        Returns:
            PromptRenderer instance
        """
        prompt = get_prompt(name, version)
        return PromptRenderer(prompt)
    
    def register_ab_test(self, prompt_name: str, versions: List[str]):
        """
        Register an A/B test for a prompt.
        
        Args:
            prompt_name: Prompt to test
            versions: List of versions to distribute traffic across
        """
        self._ab_tests[prompt_name] = versions
        logger.info(f"Registered A/B test for '{prompt_name}' with {len(versions)} versions")
    
    def get_ab_test_version(self, prompt_name: str, user_id: str) -> str:
        """
        Get version for A/B testing based on user ID.
        
        Simple hash-based distribution for consistent assignment.
        
        Args:
            prompt_name: Prompt name
            user_id: User identifier for consistent bucketing
            
        Returns:
            Version string
        """
        if prompt_name not in self._ab_tests:
            # No A/B test, return default
            return get_prompt(prompt_name).version
        
        versions = self._ab_tests[prompt_name]
        # Hash user_id to consistently assign to a version
        bucket = hash(user_id) % len(versions)
        selected_version = versions[bucket]
        
        logger.debug(f"A/B test '{prompt_name}': user {user_id} -> v{selected_version}")
        return selected_version
    
    def record_prompt_usage(
        self,
        prompt_name: str,
        version: str,
        confidence_score: Optional[float] = None,
        required_hitl: bool = False,
        error_occurred: bool = False
    ):
        """
        Record prompt usage in metrics.
        
        Wrapper around PromptMetrics.record_usage.
        """
        self.metrics.record_usage(
            prompt_name, 
            version, 
            confidence_score, 
            required_hitl, 
            error_occurred
        )
    
    def get_best_version(self, prompt_name: str, versions: List[str]) -> str:
        """
        Determine best performing version based on metrics.
        
        Ranking criteria (in order):
        1. Lowest HITL rate
        2. Highest average confidence
        3. Lowest error rate
        
        Args:
            prompt_name: Prompt name
            versions: Versions to compare
            
        Returns:
            Best performing version
        """
        if not versions:
            return get_prompt(prompt_name).version
        
        comparison = self.metrics.compare_versions(prompt_name, versions)
        
        # Rank by HITL rate (lower is better), then avg confidence (higher is better)
        ranked = sorted(
            versions,
            key=lambda v: (
                comparison[v].get("hitl_rate", 1.0),  # Lower is better
                -comparison[v].get("avg_confidence", 0.0),  # Higher is better (negated)
                comparison[v].get("error_count", float('inf'))  # Lower is better
            )
        )
        
        best = ranked[0]
        logger.info(
            f"Best version for '{prompt_name}': v{best} "
            f"(HITL rate: {comparison[best].get('hitl_rate', 0):.1%})"
        )
        return best
