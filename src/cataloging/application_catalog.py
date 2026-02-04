# src/cataloging/application_catalog.py
"""
Application inventory and cataloging.

Manages the list of applications used in the process with
deduplication and normalization.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from ..core.logger import get_logger
from ..extraction.schemas import Application

logger = get_logger(__name__)


@dataclass
class ApplicationUsage:
    """Tracks how an application is used in the process."""

    step_numbers: List[int] = field(default_factory=list)
    actions: List[str] = field(default_factory=list)
    timestamps: List[float] = field(default_factory=list)

    def add_usage(
        self,
        step_number: int,
        action: str,
        timestamp: Optional[float] = None,
    ) -> None:
        """Record application usage."""
        self.step_numbers.append(step_number)
        self.actions.append(action)
        if timestamp:
            self.timestamps.append(timestamp)


class ApplicationCatalog:
    """Catalog of applications used in the process."""

    # Common application name normalizations
    NORMALIZATION_MAP = {
        "sap": "SAP",
        "salesforce": "Salesforce",
        "sf": "Salesforce",
        "oracle": "Oracle",
        "workday": "Workday",
        "servicenow": "ServiceNow",
        "sharepoint": "SharePoint",
        "teams": "Microsoft Teams",
        "outlook": "Microsoft Outlook",
        "excel": "Microsoft Excel",
        "word": "Microsoft Word",
        "powerpoint": "Microsoft PowerPoint",
        "jira": "Jira",
        "confluence": "Confluence",
        "slack": "Slack",
        "aws": "AWS",
        "azure": "Microsoft Azure",
        "gcp": "Google Cloud Platform",
    }

    def __init__(self):
        """Initialize application catalog."""
        self.applications: Dict[str, Application] = {}
        self.usage: Dict[str, ApplicationUsage] = {}

    def add(
        self,
        application: Application,
        step_number: Optional[int] = None,
        action: Optional[str] = None,
        timestamp: Optional[float] = None,
    ) -> None:
        """
        Add an application to the catalog.

        Args:
            application: Application to add
            step_number: Optional step where used
            action: Optional action performed
            timestamp: Optional timestamp
        """
        # Normalize name
        normalized_name = self._normalize_name(application.name)
        application.name = normalized_name

        # Add or update
        if normalized_name not in self.applications:
            self.applications[normalized_name] = application
            self.usage[normalized_name] = ApplicationUsage()
            logger.debug(f"Added application: {normalized_name}")

        # Record usage
        if step_number:
            self.usage[normalized_name].add_usage(
                step_number=step_number,
                action=action or "use",
                timestamp=timestamp,
            )

    def get(self, name: str) -> Optional[Application]:
        """Get application by name."""
        normalized = self._normalize_name(name)
        return self.applications.get(normalized)

    def get_usage(self, name: str) -> Optional[ApplicationUsage]:
        """Get usage information for an application."""
        normalized = self._normalize_name(name)
        return self.usage.get(normalized)

    def list_all(self) -> List[Application]:
        """List all applications."""
        return list(self.applications.values())

    def list_names(self) -> List[str]:
        """List all application names."""
        return list(self.applications.keys())

    def exists(self, name: str) -> bool:
        """Check if application exists."""
        normalized = self._normalize_name(name)
        return normalized in self.applications

    def merge_duplicates(self) -> None:
        """Merge duplicate applications."""
        # Group by normalized name
        groups: Dict[str, List[str]] = {}

        for name in self.applications.keys():
            normalized = self._normalize_name(name)
            if normalized not in groups:
                groups[normalized] = []
            groups[normalized].append(name)

        # Merge groups with multiple entries
        for normalized, variants in groups.items():
            if len(variants) > 1:
                # Keep the first one, merge others
                primary = self.applications[normalized]

                for variant in variants[1:]:
                    if variant in self.applications:
                        other = self.applications[variant]

                        # Merge descriptions
                        if other.description and not primary.description:
                            primary.description = other.description

                        # Merge usage
                        if variant in self.usage:
                            self.usage[normalized].step_numbers.extend(
                                self.usage[variant].step_numbers
                            )
                            self.usage[normalized].actions.extend(
                                self.usage[variant].actions
                            )

                        # Remove duplicate
                        del self.applications[variant]
                        if variant in self.usage:
                            del self.usage[variant]

    def to_dict(self) -> Dict[str, Any]:
        """Convert catalog to dictionary."""
        return {
            "applications": [
                {
                    **app.to_dict(),
                    "usage": {
                        "step_numbers": self.usage[app.name].step_numbers,
                        "actions": self.usage[app.name].actions,
                    } if app.name in self.usage else {},
                }
                for app in self.applications.values()
            ],
            "total_count": len(self.applications),
        }

    def _normalize_name(self, name: str) -> str:
        """Normalize application name."""
        name_lower = name.lower().strip()

        # Check normalization map
        if name_lower in self.NORMALIZATION_MAP:
            return self.NORMALIZATION_MAP[name_lower]

        # Title case for multi-word names
        if " " in name:
            return name.title()

        # Upper case for acronyms
        if len(name) <= 4 and name.isalpha():
            return name.upper()

        return name

    def extract_from_text(
        self,
        text: str,
        step_number: Optional[int] = None,
    ) -> List[Application]:
        """
        Extract applications mentioned in text.

        Args:
            text: Text to extract from
            step_number: Optional step number

        Returns:
            List of extracted applications
        """
        found = []
        text_lower = text.lower()

        for keyword, normalized in self.NORMALIZATION_MAP.items():
            if keyword in text_lower:
                if not self.exists(normalized):
                    app = Application(name=normalized)
                    self.add(app, step_number=step_number)
                    found.append(app)

        return found