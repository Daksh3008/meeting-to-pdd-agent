# src/assembly/template_engine.py
"""
Jinja2 template processing for document generation.

Processes templates with PDD data for flexible document generation.
"""

from pathlib import Path
from typing import Any, Dict, Optional, Union

from jinja2 import Environment, FileSystemLoader, Template

from ..core.exceptions import TemplateError
from ..core.logger import get_logger
from ..extraction.schemas import PDDDocument

logger = get_logger(__name__)


class TemplateEngine:
    """Process templates with PDD data."""

    def __init__(
        self,
        template_dir: Optional[Union[str, Path]] = None,
    ):
        """
        Initialize template engine.

        Args:
            template_dir: Directory containing templates
        """
        self.template_dir = Path(template_dir) if template_dir else None
        
        if self.template_dir and self.template_dir.exists():
            self.env = Environment(loader=FileSystemLoader(str(self.template_dir)))
        else:
            self.env = Environment()

        # Add custom filters
        self.env.filters["format_date"] = self._format_date_filter
        self.env.filters["title_case"] = self._title_case_filter

    def render(
        self,
        template_name: str,
        document: PDDDocument,
    ) -> str:
        """
        Render template with PDD data.

        Args:
            template_name: Name of template file
            document: PDD document data

        Returns:
            Rendered content
        """
        try:
            template = self.env.get_template(template_name)
            context = self._create_context(document)
            return template.render(**context)
        except Exception as e:
            logger.error(f"Template rendering failed: {e}")
            raise TemplateError(
                message=f"Failed to render template: {e}",
            )

    def render_string(
        self,
        template_string: str,
        document: PDDDocument,
    ) -> str:
        """
        Render template string with PDD data.

        Args:
            template_string: Template content
            document: PDD document data

        Returns:
            Rendered content
        """
        try:
            template = Template(template_string)
            context = self._create_context(document)
            return template.render(**context)
        except Exception as e:
            logger.error(f"Template string rendering failed: {e}")
            raise TemplateError(
                message=f"Failed to render template string: {e}",
            )

    def _create_context(self, document: PDDDocument) -> Dict[str, Any]:
        """Create template context from PDD."""
        return {
            "metadata": document.metadata,
            "process": document.process,
            "applications": document.applications,
            "inputs": document.inputs,
            "outputs": document.outputs,
            "business_rules": document.business_rules,
            "assumptions": document.assumptions,
            "constraints": document.constraints,
            "risks": document.risks,
            "doc": document,
        }

    @staticmethod
    def _format_date_filter(value, format: str = "%Y-%m-%d") -> str:
        """Format date filter."""
        if value is None:
            return ""
        return value.strftime(format)

    @staticmethod
    def _title_case_filter(value: str) -> str:
        """Title case filter."""
        if not value:
            return ""
        return value.title()
