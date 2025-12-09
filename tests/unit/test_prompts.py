"""
Unit Tests for Prompt Templates
"""

import pytest
from cognirule.prompts.prompt_templates import (
    PromptTemplate,
    RULE_EXTRACTION_PROMPT,
    LOGIC_CONFIDENCE_PROMPT,
    get_prompt,
)


class TestPromptTemplate:
    """Test PromptTemplate base class"""
    
    def test_template_creation(self):
        """Test creating a prompt template"""
        template = PromptTemplate(
            name="test_prompt",
            version="1.0.0",
            template="Hello {name}, you are {age} years old.",
            parameters=["name", "age"],
            description="Test template"
        )
        
        assert template.name == "test_prompt"
        assert template.version == "1.0.0"
        assert len(template.parameters) == 2
    
    def test_render_with_all_parameters(self):
        """Test rendering with all parameters provided"""
        template = PromptTemplate(
            name="test",
            version="1.0.0",
            template="Hello {name}!",
            parameters=["name"]
        )
        
        rendered = template.render(name="Alice")
        assert rendered == "Hello Alice!"
    
    def test_render_missing_parameters(self):
        """Test rendering fails with missing parameters"""
        template = PromptTemplate(
            name="test",
            version="1.0.0",
            template="Hello {name}, you are {age} years old.",
            parameters=["name", "age"]
        )
        
        with pytest.raises(ValueError, match="Missing required parameters"):
            template.render(name="Alice")  # Missing 'age'
    
    def test_render_extra_parameters_ignored(self):
        """Test extra parameters are ignored"""
        template = PromptTemplate(
            name="test",
            version="1.0.0",
            template="Hello {name}!",
            parameters=["name"]
        )
        
        # Should work, extra params ignored
        rendered = template.render(name="Alice", extra="ignored")
        assert rendered == "Hello Alice!"


class TestPredefinedPrompts:
    """Test predefined prompt templates"""
    
    def test_rule_extraction_prompt(self):
        """Test RULE_EXTRACTION_PROMPT structure"""
        assert RULE_EXTRACTION_PROMPT.name == "rule_extraction"
        assert RULE_EXTRACTION_PROMPT.version == "1.0.0"
        assert "source_text" in RULE_EXTRACTION_PROMPT.parameters
        assert "line_of_business" in RULE_EXTRACTION_PROMPT.parameters
    
    def test_rule_extraction_render(self):
        """Test rendering rule extraction prompt"""
        rendered = RULE_EXTRACTION_PROMPT.render(
            source_text="Drivers must be 25 or older.",
            line_of_business="Commercial Auto"
        )
        
        assert "Drivers must be 25 or older" in rendered
        assert "Commercial Auto" in rendered
        assert "conditions" in rendered.lower()
        assert "action" in rendered.lower()
    
    def test_logic_confidence_prompt(self):
        """Test LOGIC_CONFIDENCE_PROMPT structure"""
        assert LOGIC_CONFIDENCE_PROMPT.name == "logic_confidence"
        assert "source_text" in LOGIC_CONFIDENCE_PROMPT.parameters
        assert "extracted_conditions" in LOGIC_CONFIDENCE_PROMPT.parameters
    
    def test_logic_confidence_render(self):
        """Test rendering logic confidence prompt"""
        rendered = LOGIC_CONFIDENCE_PROMPT.render(
            source_text="Applicants must be at least 25 years old.",
            extracted_conditions='[{"field": "age", "operator": ">=", "value": 25}]'
        )
        
        assert "at least 25" in rendered
        assert ">=" in rendered
        assert "logic_score" in rendered.lower()


class TestPromptRegistry:
    """Test prompt registry and get_prompt function"""
    
    def test_get_prompt_by_name(self):
        """Test retrieving prompt by name"""
        prompt = get_prompt("rule_extraction")
        
        assert prompt.name == "rule_extraction"
        assert isinstance(prompt, PromptTemplate)
    
    def test_get_prompt_invalid_name(self):
        """Test error on invalid prompt name"""
        with pytest.raises(KeyError, match="not found in registry"):
            get_prompt("nonexistent_prompt")
    
    def test_all_prompts_accessible(self):
        """Test all 10 prompts are accessible"""
        prompt_names = [
            "rule_extraction",
            "condition_parsing",
            "action_extraction",
            "logic_confidence",
            "syntax_confidence",
            "trace_confidence",
            "product_classification",
            "section_boundary",
            "bias_detection",
            "conflict_detection",
        ]
        
        for name in prompt_names:
            prompt = get_prompt(name)
            assert prompt.name == name
            assert isinstance(prompt, PromptTemplate)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
