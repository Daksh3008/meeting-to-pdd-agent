# src/exceptions/exception_handler.py
"""
Exception documentation and cataloging.

Manages exception handling documentation for process steps.
"""

from typing import Any, Dict, List, Optional

from ..core.logger import get_logger
from ..extraction.schemas import ExceptionHandling, ExceptionSeverity

logger = get_logger(__name__)


class ExceptionCatalog:
    """Catalog of exception handling scenarios."""

    # Common exception patterns
    EXCEPTION_PATTERNS = {
        "timeout": {
            "description": "Operation timed out",
            "severity": ExceptionSeverity.HIGH,
        },
        "not_found": {
            "description": "Record or resource not found",
            "severity": ExceptionSeverity.MEDIUM,
        },
        "invalid_input": {
            "description": "Invalid input data",
            "severity": ExceptionSeverity.MEDIUM,
        },
        "unauthorized": {
            "description": "Access denied or unauthorized",
            "severity": ExceptionSeverity.HIGH,
        },
        "system_error": {
            "description": "System or application error",
            "severity": ExceptionSeverity.CRITICAL,
        },
        "network_error": {
            "description": "Network connectivity issue",
            "severity": ExceptionSeverity.HIGH,
        },
        "validation_failed": {
            "description": "Data validation failed",
            "severity": ExceptionSeverity.MEDIUM,
        },
    }

    def __init__(self):
        """Initialize exception catalog."""
        self.exceptions: Dict[str, ExceptionHandling] = {}
        self.step_mappings: Dict[int, List[str]] = {}  # step_number -> exception_ids

    def add(
        self,
        exception: ExceptionHandling,
        step_number: Optional[int] = None,
    ) -> None:
        """
        Add an exception to the catalog.

        Args:
            exception: Exception handling to add
            step_number: Optional step number where applicable
        """
        self.exceptions[exception.id] = exception
        
        if step_number:
            if step_number not in self.step_mappings:
                self.step_mappings[step_number] = []
            self.step_mappings[step_number].append(exception.id)

        logger.debug(f"Added exception: {exception.id}")

    def get(self, exception_id: str) -> Optional[ExceptionHandling]:
        """Get exception by ID."""
        return self.exceptions.get(exception_id)

    def get_for_step(self, step_number: int) -> List[ExceptionHandling]:
        """Get exceptions applicable to a step."""
        exception_ids = self.step_mappings.get(step_number, [])
        return [
            self.exceptions[eid]
            for eid in exception_ids
            if eid in self.exceptions
        ]

    def list_all(self) -> List[ExceptionHandling]:
        """List all exceptions."""
        return list(self.exceptions.values())

    def list_by_severity(self, severity: ExceptionSeverity) -> List[ExceptionHandling]:
        """List exceptions by severity."""
        return [
            exc for exc in self.exceptions.values()
            if exc.severity == severity
        ]

    def create_from_pattern(
        self,
        pattern: str,
        step_number: Optional[int] = None,
    ) -> Optional[ExceptionHandling]:
        """
        Create exception from predefined pattern.

        Args:
            pattern: Pattern name
            step_number: Optional step number

        Returns:
            Created exception or None
        """
        if pattern not in self.EXCEPTION_PATTERNS:
            return None

        pattern_data = self.EXCEPTION_PATTERNS[pattern]
        
        exception_id = f"E{len(self.exceptions) + 1:03d}"
        
        exception = ExceptionHandling(
            id=exception_id,
            description=pattern_data["description"],
            trigger=pattern,
            severity=pattern_data["severity"],
            handling_steps=["Retry operation", "Log error", "Notify user"],
        )

        self.add(exception, step_number)
        return exception

    def to_dict(self) -> Dict[str, Any]:
        """Convert catalog to dictionary."""
        return {
            "exceptions": [exc.to_dict() for exc in self.exceptions.values()],
            "step_mappings": self.step_mappings,
            "by_severity": {
                severity.value: len(self.list_by_severity(severity))
                for severity in ExceptionSeverity
            },
        }

    def get_severity_summary(self) -> Dict[str, int]:
        """Get count of exceptions by severity."""
        summary: Dict[str, int] = {}
        for severity in ExceptionSeverity:
            summary[severity.value] = len(self.list_by_severity(severity))
        return summary
