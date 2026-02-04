# src/validation/quality_scorer.py
"""
Semantic quality scoring for PDD documents.

Scores PDD quality based on completeness, clarity, and consistency.
"""

from typing import Any, Dict, List, Optional

from ..core.llm_manager import LLMManager
from ..core.logger import get_logger
from ..extraction.schemas import PDDDocument

logger = get_logger(__name__)


class QualityScorer:
    """Score PDD document quality."""

    def __init__(self, llm_manager: Optional[LLMManager] = None):
        """
        Initialize quality scorer.

        Args:
            llm_manager: Optional LLM manager
        """
        self.llm_manager = llm_manager

    def score(self, document: PDDDocument) -> Dict[str, Any]:
        """
        Calculate quality scores for PDD.

        Args:
            document: PDD document

        Returns:
            Quality scores dictionary
        """
        scores = {
            "completeness": self._score_completeness(document),
            "clarity": self._score_clarity(document),
            "consistency": self._score_consistency(document),
            "structure": self._score_structure(document),
        }

        # Overall score
        scores["overall"] = round(
            sum(scores.values()) / len(scores), 2
        )

        return scores

    def _score_completeness(self, document: PDDDocument) -> float:
        """Score document completeness (0-1)."""
        scores = []

        # Metadata completeness
        meta_score = 0.0
        if document.metadata.title:
            meta_score += 0.3
        if document.metadata.author:
            meta_score += 0.2
        if document.metadata.version:
            meta_score += 0.2
        if document.metadata.source_meeting:
            meta_score += 0.3
        scores.append(meta_score)

        # Process completeness
        process_score = 0.0
        steps = document.process.steps
        if steps:
            process_score += 0.4

            # Check step details
            detailed_steps = sum(
                1 for s in steps
                if s.description and s.instructions
            )
            process_score += 0.4 * (detailed_steps / len(steps))

            # Check for actors
            steps_with_actors = sum(1 for s in steps if s.actor)
            process_score += 0.2 * (steps_with_actors / len(steps))
        scores.append(process_score)

        # Application catalog completeness
        app_score = 0.0
        if document.applications:
            app_score = 0.5
            detailed_apps = sum(
                1 for a in document.applications
                if a.description and a.type
            )
            app_score += 0.5 * (detailed_apps / len(document.applications))
        scores.append(app_score)

        return round(sum(scores) / len(scores), 2)

    def _score_clarity(self, document: PDDDocument) -> float:
        """Score document clarity (0-1)."""
        scores = []

        # Step clarity
        step_scores = []
        for step in document.process.steps:
            clarity = 0.0

            # Description length (not too short, not too long)
            if step.description:
                words = len(step.description.split())
                if 10 <= words <= 100:
                    clarity += 0.4
                elif words > 5:
                    clarity += 0.2

            # Instructions clarity
            if step.instructions:
                clarity += 0.3
                # Check for clear action verbs
                action_words = ["click", "enter", "select", "open", "navigate", "submit"]
                has_actions = any(
                    word in " ".join(step.instructions).lower()
                    for word in action_words
                )
                if has_actions:
                    clarity += 0.3

            step_scores.append(clarity)

        if step_scores:
            scores.append(sum(step_scores) / len(step_scores))

        return round(sum(scores) / len(scores), 2) if scores else 0.0

    def _score_consistency(self, document: PDDDocument) -> float:
        """Score document consistency (0-1)."""
        scores = []

        # Step numbering consistency
        if document.process.steps:
            step_numbers = [s.step_number for s in document.process.steps]
            expected = list(range(1, len(step_numbers) + 1))
            if sorted(step_numbers) == expected:
                scores.append(1.0)
            else:
                scores.append(0.5)

        # Application reference consistency
        if document.applications:
            app_names = {a.name for a in document.applications}
            step_apps = set()
            for step in document.process.steps:
                if step.application:
                    step_apps.add(step.application)

            if step_apps.issubset(app_names):
                scores.append(1.0)
            else:
                scores.append(0.5)

        return round(sum(scores) / len(scores), 2) if scores else 0.0

    def _score_structure(self, document: PDDDocument) -> float:
        """Score document structure (0-1)."""
        scores = []

        # Process structure
        if document.process.steps:
            scores.append(0.5)

            # Check for decisions
            if document.process.decisions:
                scores.append(0.25)

            # Check for exceptions
            if document.process.exceptions:
                scores.append(0.25)

        # I/O structure
        if document.inputs or document.outputs:
            scores.append(0.5)

        # Business rules
        if document.business_rules:
            scores.append(0.5)

        return round(sum(scores) / len(scores), 2) if scores else 0.0

    def get_quality_rating(self, score: float) -> str:
        """
        Get quality rating from score.

        Args:
            score: Quality score (0-1)

        Returns:
            Quality rating string
        """
        if score >= 0.9:
            return "Excellent"
        elif score >= 0.75:
            return "Good"
        elif score >= 0.6:
            return "Acceptable"
        elif score >= 0.4:
            return "Needs Improvement"
        else:
            return "Poor"