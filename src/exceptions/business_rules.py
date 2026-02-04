# src/exceptions/business_rules.py
"""
Business rules extraction and management.

Extracts and catalogs business rules from meeting content.
"""

from typing import Any, Dict, List, Optional

from ..core.llm_manager import LLMManager
from ..core.logger import get_logger
from ..extraction.schemas import BusinessRule

logger = get_logger(__name__)


class BusinessRulesExtractor:
    """Extract business rules from transcript content."""

    # Rule indicator phrases
    RULE_INDICATORS = [
        "must",
        "should",
        "required",
        "mandatory",
        "needs to",
        "has to",
        "cannot",
        "must not",
        "policy",
        "rule",
        "standard",
        "threshold",
        "limit",
        "minimum",
        "maximum",
        "at least",
        "at most",
        "no more than",
        "no less than",
    ]

    def __init__(self, llm_manager: Optional[LLMManager] = None):
        """
        Initialize business rules extractor.

        Args:
            llm_manager: Optional LLM manager
        """
        self.llm_manager = llm_manager
        self.rules: Dict[str, BusinessRule] = {}

    def extract_from_text(
        self,
        text: str,
        use_llm: bool = True,
    ) -> List[BusinessRule]:
        """
        Extract business rules from text.

        Args:
            text: Text to extract from
            use_llm: Whether to use LLM for extraction

        Returns:
            List of extracted rules
        """
        rules = []

        # Rule-based extraction
        if self._contains_rule_indicators(text):
            rule_id = f"R{len(self.rules) + 1:03d}"
            
            if use_llm and self.llm_manager:
                try:
                    rule = self._extract_with_llm(text, rule_id)
                    if rule:
                        rules.append(rule)
                except Exception as e:
                    logger.warning(f"LLM rule extraction failed: {e}")
            else:
                # Simple extraction
                rule = BusinessRule(
                    id=rule_id,
                    description=text[:200],
                )
                rules.append(rule)

        # Add to catalog
        for rule in rules:
            self.rules[rule.id] = rule

        return rules

    def extract_from_segments(
        self,
        segments: List[Dict[str, Any]],
        use_llm: bool = True,
    ) -> List[BusinessRule]:
        """
        Extract rules from multiple segments.

        Args:
            segments: List of transcript segments
            use_llm: Whether to use LLM

        Returns:
            List of extracted rules
        """
        all_rules = []
        
        for segment in segments:
            text = segment.get("text", "")
            rules = self.extract_from_text(text, use_llm)
            all_rules.extend(rules)

        return all_rules

    def get(self, rule_id: str) -> Optional[BusinessRule]:
        """Get rule by ID."""
        return self.rules.get(rule_id)

    def list_all(self) -> List[BusinessRule]:
        """List all rules."""
        return list(self.rules.values())

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "rules": [rule.to_dict() for rule in self.rules.values()],
            "total_count": len(self.rules),
        }

    def _contains_rule_indicators(self, text: str) -> bool:
        """Check if text contains rule indicators."""
        text_lower = text.lower()
        return any(
            indicator in text_lower
            for indicator in self.RULE_INDICATORS
        )

    def _extract_with_llm(
        self,
        text: str,
        rule_id: str,
    ) -> Optional[BusinessRule]:
        """Extract rule using LLM."""
        if not self.llm_manager:
            return None

        prompt = f"""Extract the business rule from the following text.

Text: "{text}"

Respond with a JSON object in this exact format:
{{
    "description": "<clear description of the rule>",
    "condition": "<when this rule applies>",
    "action": "<what the rule requires>",
    "source": "<source of the rule if mentioned>"
}}

If no clear rule is present, return null."""

        try:
            response = self.llm_manager.generate_json(
                prompt=prompt,
                temperature=0.2,
            )

            if response:
                return BusinessRule(
                    id=rule_id,
                    description=response.get("description", text[:200]),
                    condition=response.get("condition"),
                    action=response.get("action"),
                    source=response.get("source"),
                )

        except Exception as e:
            logger.warning(f"LLM extraction failed: {e}")

        return None
