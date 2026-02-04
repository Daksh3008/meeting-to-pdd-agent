# src/validation/report_generator.py
"""
Validation report generation.

Generates detailed validation reports for PDD documents.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

from ..core.logger import get_logger
from .quality_scorer import QualityScorer
from .validator import PDDValidator, ValidationResult

logger = get_logger(__name__)


class ValidationReportGenerator:
    """Generate validation reports."""

    def __init__(
        self,
        validator: Optional[PDDValidator] = None,
        scorer: Optional[QualityScorer] = None,
    ):
        """
        Initialize report generator.

        Args:
            validator: PDD validator
            scorer: Quality scorer
        """
        self.validator = validator or PDDValidator()
        self.scorer = scorer

    def generate(
        self,
        document,
        output_path: Optional[Union[str, Path]] = None,
    ) -> Dict[str, Any]:
        """
        Generate validation report.

        Args:
            document: PDD document
            output_path: Optional output path for report

        Returns:
            Report data dictionary
        """
        # Run validation
        validation_results = self.validator.validate(document)
        validation_summary = self.validator.get_validation_summary(validation_results)

        # Run scoring if available
        quality_scores = None
        if self.scorer:
            quality_scores = self.scorer.score(document)

        report = {
            "generated_at": datetime.utcnow().isoformat(),
            "document_title": document.metadata.title,
            "validation": {
                "results": [r.to_dict() for r in validation_results],
                "summary": validation_summary,
            },
            "quality": quality_scores,
        }

        # Save report if path provided
        if output_path:
            self._save_report(report, output_path)

        return report

    def generate_word_report(
        self,
        document,
        output_path: Union[str, Path],
    ) -> Path:
        """
        Generate Word validation report.

        Args:
            document: PDD document
            output_path: Output path

        Returns:
            Path to generated report
        """
        output_path = Path(output_path)
        
        # Run validation
        validation_results = self.validator.validate(document)
        validation_summary = self.validator.get_validation_summary(validation_results)
        
        # Run scoring
        quality_scores = None
        if self.scorer:
            quality_scores = self.scorer.score(document)

        # Create document
        doc = Document()

        # Title
        title = doc.add_heading("PDD Validation Report", level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        # Document info
        doc.add_heading("Document Information", level=1)
        info_table = doc.add_table(rows=3, cols=2)
        info_table.style = "Light Grid Accent 1"
        
        info_data = [
            ("Document Title", document.metadata.title),
            ("Version", document.metadata.version),
            ("Generated", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")),
        ]
        
        for i, (label, value) in enumerate(info_data):
            row = info_table.rows[i]
            row.cells[0].text = label
            row.cells[1].text = str(value)

        doc.add_paragraph()

        # Validation Summary
        doc.add_heading("Validation Summary", level=1)
        
        summary_table = doc.add_table(rows=4, cols=2)
        summary_table.style = "Light Grid Accent 1"
        
        summary_data = [
            ("Total Checks", str(validation_summary["total_checks"])),
            ("Passed", str(validation_summary["passed"])),
            ("Failed", str(validation_summary["failed"])),
            ("Overall Status", "PASS" if validation_summary["is_valid"] else "FAIL"),
        ]
        
        for i, (label, value) in enumerate(summary_data):
            row = summary_table.rows[i]
            row.cells[0].text = label
            row.cells[1].text = value
            
            # Color code status
            if label == "Overall Status":
                if value == "PASS":
                    row.cells[1].paragraphs[0].runs[0].font.color.rgb = RGBColor(0, 128, 0)
                else:
                    row.cells[1].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 0, 0)

        doc.add_paragraph()

        # Quality Scores
        if quality_scores:
            doc.add_heading("Quality Scores", level=1)
            
            score_table = doc.add_table(rows=0, cols=2)
            score_table.style = "Light Grid Accent 1"
            
            for category, score in quality_scores.items():
                if category != "overall":
                    row = score_table.add_row().cells
                    row[0].text = category.replace("_", " ").title()
                    row[1].text = f"{score * 100:.0f}%"
            
            # Overall score
            doc.add_paragraph()
            p = doc.add_paragraph()
            p.add_run(f"Overall Quality Score: {quality_scores['overall'] * 100:.0f}%").bold = True

        doc.add_paragraph()

        # Detailed Results
        doc.add_heading("Detailed Validation Results", level=1)
        
        for result in validation_results:
            # Determine heading based on severity
            if result.passed:
                heading = doc.add_paragraph()
                heading.add_run("✓ ").font.color.rgb = RGBColor(0, 128, 0)
                heading.add_run(result.message)
            else:
                heading = doc.add_paragraph()
                if result.severity == "error":
                    heading.add_run("✗ ").font.color.rgb = RGBColor(255, 0, 0)
                else:
                    heading.add_run("⚠ ").font.color.rgb = RGBColor(255, 165, 0)
                heading.add_run(result.message)
                
                if result.details:
                    details = doc.add_paragraph()
                    details.add_run(f"Details: {result.details}").italic = True

        # Save
        output_path.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(output_path))

        logger.info(f"Validation report saved: {output_path}")
        return output_path

    def _save_report(
        self,
        report: Dict[str, Any],
        output_path: Union[str, Path],
    ) -> None:
        """Save report to JSON file."""
        import json
        
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        
        logger.info(f"Validation report saved: {output_path}")
