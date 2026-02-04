# src/validation/validator.py
"""
PDD validation for completeness and consistency.

Validates generated PDD documents against quality standards.
"""

from typing import Any, Dict, List, Optional

from ..core.exceptions import ValidationError
from ..core.logger import get_logger
from ..extraction.schemas import PDDDocument

logger = get_logger(__name__)


class ValidationResult:
    """Result of validation check."""

    def __init__(
        self,
        passed: bool,
        message: str,
        severity: str = "error",
        details: Optional[Dict] = None,
    ):
        self.passed = passed
        self.message = message
        self.severity = severity
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "passed": self.passed,
            "message": self.message,
            "severity": self.severity,
            "details": self.details,
        }


class PDDValidator:
    """Validate PDD documents."""

    def __init__(self):
        """Initialize validator."""
        self.validation_rules = [
            self._validate_metadata,
            self._validate_process_steps,
            self._validate_applications,
            self._validate_decisions,
            self._validate_exceptions,
        ]

    def validate(self, document: PDDDocument) -> List[ValidationResult]:
        """
        Validate a PDD document.

        Args:
            document: PDD document to validate

        Returns:
            List of validation results
        """
        results = []

        for rule in self.validation_rules:
            try:
                result = rule(document)
                if result:
                    results.append(result)
            except Exception as e:
                logger.warning(f"Validation rule failed: {e}")
                results.append(
                    ValidationResult(
                        passed=False,
                        message=f"Validation rule error: {e}",
                        severity="warning",
                    )
                )

        return results

    def is_valid(
        self,
        document: PDDDocument,
        fail_on_warnings: bool = False,
    ) -> bool:
        """
        Check if document is valid.

        Args:
            document: PDD document
            fail_on_warnings: Whether warnings count as failures

        Returns:
            True if valid
        """
        results = self.validate(document)
        
        for result in results:
            if not result.passed:
                if result.severity == "error" or fail_on_warnings:
                    return False

        return True

    def _validate_metadata(self, document: PDDDocument) -> Optional[ValidationResult]:
        """Validate document metadata."""
        errors = []

        if not document.metadata.title:
            errors.append("Title is required")

        if not document.metadata.version:
            errors.append("Version is required")

        if errors:
            return ValidationResult(
                passed=False,
                message="Metadata validation failed",
                severity="error",
                details={"errors": errors},
            )

        return ValidationResult(
            passed=True,
            message="Metadata is valid",
        )

    def _validate_process_steps(
        self, document: PDDDocument
    ) -> Optional[ValidationResult]:
        """Validate process steps."""
        steps = document.process.steps

        if not steps:
            return ValidationResult(
                passed=False,
                message="No process steps defined",
                severity="error",
            )

        errors = []

        # Check for sequential numbering
        expected_number = 1
        for step in sorted(steps, key=lambda s: s.step_number):
            if step.step_number != expected_number:
                errors.append(
                    f"Step numbering gap: expected {expected_number}, got {step.step_number}"
                )
            expected_number += 1

        # Check for missing descriptions
        for step in steps:
            if not step.description:
                errors.append(f"Step {step.step_number} has no description")

        if errors:
            return ValidationResult(
                passed=False,
                message="Process step validation failed",
                severity="warning",
                details={"errors": errors},
            )

        return ValidationResult(
            passed=True,
            message=f"Process steps valid ({len(steps)} steps)",
        )

    def _validate_applications(
        self, document: PDDDocument
    ) -> Optional[ValidationResult]:
        """Validate applications catalog."""
        apps = document.applications

        if not apps:
            return ValidationResult(
                passed=True,
                message="No applications defined (optional)",
                severity="info",
            )

        # Check for applications referenced in steps but not cataloged
        step_apps = set()
        for step in document.process.steps:
            if step.application:
                step_apps.add(step.application)

        cataloged_apps = {app.name for app in apps}
        missing_apps = step_apps - cataloged_apps

        if missing_apps:
            return ValidationResult(
                passed=False,
                message="Applications referenced but not cataloged",
                severity="warning",
                details={"missing": list(missing_apps)},
            )

        return ValidationResult(
            passed=True,
            message=f"Applications valid ({len(apps)} applications)",
        )

    def _validate_decisions(self, document: PDDDocument) -> Optional[ValidationResult]:
        """Validate decision points."""
        decisions = document.process.decisions

        if not decisions:
            return ValidationResult(
                passed=True,
                message="No decision points defined (optional)",
                severity="info",
            )

        errors = []

        for decision in decisions:
            if not decision.condition:
                errors.append(f"Decision {decision.id} has no condition")
            if not decision.true_branch:
                errors.append(f"Decision {decision.id} has no true branch")
            if not decision.false_branch:
                errors.append(f"Decision {decision.id} has no false branch")

        if errors:
            return ValidationResult(
                passed=False,
                message="Decision validation failed",
                severity="warning",
                details={"errors": errors},
            )

        return ValidationResult(
            passed=True,
            message=f"Decisions valid ({len(decisions)} decisions)",
        )

    def _validate_exceptions(self, document: PDDDocument) -> Optional[ValidationResult]:
        """Validate exception handling."""
        exceptions = document.process.exceptions

        if not exceptions:
            return ValidationResult(
                passed=True,
                message="No exceptions defined (optional)",
                severity="info",
            )

        errors = []

        for exc in exceptions:
            if not exc.trigger:
                errors.append(f"Exception {exc.id} has no trigger defined")
            if not exc.handling_steps:
                errors.append(f"Exception {exc.id} has no handling steps")

        if errors:
            return ValidationResult(
                passed=False,
                message="Exception validation failed",
                severity="warning",
                details={"errors": errors},
            )

        return ValidationResult(
            passed=True,
            message=f"Exceptions valid ({len(exceptions)} exceptions)",
        )

    def get_validation_summary(
        self,
        results: List[ValidationResult],
    ) -> Dict[str, Any]:
        """
        Get summary of validation results.

        Args:
            results: Validation results

        Returns:
            Summary dictionary
        """
        total = len(results)
        passed = sum(1 for r in results if r.passed)
        failed = total - passed

        by_severity = {"error": 0, "warning": 0, "info": 0}
        for result in results:
            if not result.passed:
                by_severity[result.severity] += 1

        return {
            "total_checks": total,
            "passed": passed,
            "failed": failed,
            "by_severity": by_severity,
            "is_valid": failed == 0 or by_severity["error"] == 0,
        }
