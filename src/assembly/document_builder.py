"""
Professional Word document assembly for PDD generation.

Creates enterprise-grade Process Definition Documents with proper structure,
hierarchical numbering, tables, flowcharts, and embedded screenshots.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.shared import Inches, Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from ..core.exceptions import DocumentAssemblyError
from ..core.logger import get_logger
from ..extraction.schemas import PDDDocument, ProcessStep

logger = get_logger(__name__)


class DocumentBuilder:
    """Build professional PDD Word documents with proper structure."""

    def __init__(self, template_path: Optional[Union[str, Path]] = None):
        """Initialize document builder."""
        self.template_path = Path(template_path) if template_path else None
        self._document: Optional[Document] = None
        self._frame_paths: Dict[int, Path] = {}
        self._flowchart_path: Optional[Path] = None

    def build(
        self,
        document: PDDDocument,
        output_path: Union[str, Path],
        frame_paths: Optional[Dict[int, Path]] = None,
        flowchart_path: Optional[Path] = None,
    ) -> Path:
        """
        Build complete PDD Word document.
        
        Args:
            document: PDD document data
            output_path: Output file path
            frame_paths: Dictionary mapping step numbers to frame image paths
            flowchart_path: Path to flowchart image
            
        Returns:
            Path to generated document
        """
        output_path = Path(output_path)
        self._frame_paths = frame_paths or {}
        self._flowchart_path = flowchart_path
        
        logger.info(f"Building PDD document: {output_path.name}")

        try:
            # Create document
            if self.template_path and self.template_path.exists():
                self._document = Document(str(self.template_path))
            else:
                self._document = Document()

            # Set default font
            self._set_default_font()

            # Build document sections in order
            self._add_title_page(document)
            self._add_table_of_contents()
            self._add_document_control(document)
            self._add_general_process_description(document)
            self._add_handling_events(document)
            self._add_step_by_step_documentation(document)
            self._add_applications_catalog(document)
            self._add_io_section(document)
            self._add_business_rules_section(document)

            # Save document
            output_path.parent.mkdir(parents=True, exist_ok=True)
            self._document.save(str(output_path))

            logger.info(f"Document saved: {output_path}")
            return output_path

        except Exception as e:
            logger.error(f"Document build failed: {e}")
            raise DocumentAssemblyError(message=f"Failed to build document: {e}")

    def _set_default_font(self):
        """Set default font for the document."""
        style = self._document.styles['Normal']
        font = style.font
        font.name = 'Arial'
        font.size = Pt(11)

    def _add_title_page(self, document: PDDDocument):
        """Add professional title page."""
        doc = self._document

        # Process Name (Main Title)
        title = doc.add_heading(document.metadata.title, level=0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Process Definition Document subtitle
        subtitle = doc.add_paragraph()
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = subtitle.add_run("Process Definition Document (PDD)")
        run.bold = True
        run.font.size = Pt(14)
        run.font.name = 'Arial'
        
        # Add spacing
        doc.add_paragraph()
        doc.add_paragraph()
        
        # Add page break
        doc.add_page_break()

    def _add_table_of_contents(self):
        """Add Table of Contents section."""
        doc = self._document
        
        # TOC Heading
        heading = doc.add_heading("TABLE OF CONTENTS", level=1)
        heading.runs[0].font.size = Pt(14)
        heading.runs[0].font.bold = True
        
        # TOC Items with proper indentation
        toc_items = [
            ("1. Document Control", 0),
            ("   1.1 Version Control", 1),
            ("   1.2 Document Review and Sign-Off", 1),
            ("2. General Process Description", 0),
            ("   2.1 Document Purpose", 1),
            ("   2.2 Process Summary", 1),
            ("   2.3 Data Flow & Applications", 1),
            ("      2.3.1 Applications Interacted With", 2),
            ("   2.4 Inputs and Outputs", 1),
            ("   2.5 High-Level Process Flow", 1),
            ("   2.6 Business Rules", 1),
            ("3. Handling Events – Known, Unknown, and Other", 0),
            ("   3.1 Known Exceptions", 1),
            ("   3.2 Unknown and Other Exceptions", 1),
            ("4. Step-by-Step Process Documentation", 0),
            ("   4.1 Step-by-Step Description", 1),
        ]
        
        for text, indent_level in toc_items:
            p = doc.add_paragraph()
            run = p.add_run(text)
            if indent_level == 0:
                run.bold = True
                run.font.size = Pt(11)
            else:
                run.font.size = Pt(10)
            
            # Add indentation
            if indent_level > 0:
                p.paragraph_format.left_indent = Inches(0.3 * indent_level)
        
        doc.add_page_break()

    def _add_document_control(self, document: PDDDocument):
        """Add Document Control section (Section 1)."""
        doc = self._document
        
        # Section 1 Header
        doc.add_heading("1. DOCUMENT CONTROL", level=1)
        
        # 1.1 Version Control
        doc.add_heading("1.1 Version Control", level=2)
        
        note = doc.add_paragraph()
        note_run = note.add_run("** Only document version checkpoint when shared with a primary stakeholder. **")
        note_run.italic = True
        note_run.font.size = Pt(9)
        
        # Version Control Table
        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        table.autofit = False
        table.allow_autofit = False
        
        # Set column widths
        widths = [Inches(1.0), Inches(1.5), Inches(2.0), Inches(2.5)]
        for i, width in enumerate(widths):
            table.columns[i].width = width
        
        # Header row
        hdr_cells = table.rows[0].cells
        headers = ["Version", "Date", "Author", "Description"]
        for i, header in enumerate(headers):
            hdr_cells[i].text = header
            for paragraph in hdr_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.bold = True
                    run.font.size = Pt(10)
        
        # Data row
        row = table.add_row().cells
        row[0].text = document.metadata.version
        row[1].text = document.metadata.created_at.strftime("%Y-%m-%d") if document.metadata.created_at else datetime.now().strftime("%Y-%m-%d")
        row[2].text = document.metadata.author or "Not specified"
        row[3].text = "Initial document creation"
        
        for cell in row:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.font.size = Pt(10)
        
        doc.add_paragraph()
        
        # 1.2 Document Review and Sign-Off
        doc.add_heading("1.2 Document Review and Sign-Off", level=2)
        
        # Sign-off table
        signoff_table = doc.add_table(rows=3, cols=3)
        signoff_table.style = "Table Grid"
        
        # Set column widths
        widths = [Inches(2.0), Inches(2.5), Inches(2.5)]
        for i, width in enumerate(widths):
            signoff_table.columns[i].width = width
        
        # Header
        hdr = signoff_table.rows[0].cells
        headers = ["Role", "Name", "Signature / Date"]
        for i, header in enumerate(headers):
            hdr[i].text = header
            for paragraph in hdr[i].paragraphs:
                for run in paragraph.runs:
                    run.bold = True
                    run.font.size = Pt(10)
        
        # Data rows
        roles = [("Process Owner", "", ""), ("Automation Lead", "", "")]
        for i, (role, name, sig) in enumerate(roles, 1):
            row = signoff_table.rows[i].cells
            row[0].text = role
            row[1].text = name
            row[2].text = sig
            for cell in row:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)
        
        doc.add_page_break()

    def _add_general_process_description(self, document: PDDDocument):
        """Add General Process Description section (Section 2)."""
        doc = self._document
        
        # Section 2 Header
        doc.add_heading("2. GENERAL PROCESS DESCRIPTION", level=1)
        
        # 2.1 Document Purpose
        doc.add_heading("2.1 DOCUMENT PURPOSE", level=2)
        
        purpose_text = """The purpose of the Process Design Document (PDD) is to capture the business-related details of the process being automated. It describes how the virtual workforce will operate. The PDD is a key input for the technical design of the solution.

Overall, the PDD ensures:
• Process requirements are captured in line with standards.
• It provides information on the process flow and detailed steps.
• Understanding of the expected results and objectives."""
        
        for line in purpose_text.split('\n'):
            if line.strip():
                if line.startswith('•'):
                    p = doc.add_paragraph(line, style='List Bullet')
                else:
                    p = doc.add_paragraph(line)
                for run in p.runs:
                    run.font.size = Pt(11)
        
        # 2.2 Process Summary
        doc.add_heading("2.2 PROCESS SUMMARY", level=2)
        
        if document.process_overview:
            p = doc.add_paragraph(document.process_overview)
            for run in p.runs:
                run.font.size = Pt(11)
        else:
            # Generate summary from process
            summary = self._generate_process_summary(document)
            p = doc.add_paragraph(summary)
            for run in p.runs:
                run.font.size = Pt(11)
        
        # 2.3 Data Flow & Applications
        doc.add_heading("2.3 DATA FLOW & APPLICATIONS", level=2)
        
        # 2.3.1 Applications Interacted With
        doc.add_heading("2.3.1 Applications Interacted With", level=3)
        
        if document.applications:
            apps_text = "The process interacts with the following applications:\n\n"
            for app in document.applications:
                apps_text += f"• {app.name}"
                if app.type:
                    apps_text += f" ({app.type})"
                if app.description:
                    apps_text += f" - {app.description}"
                apps_text += "\n"
            
            for line in apps_text.strip().split('\n'):
                if line.strip():
                    if line.startswith('•'):
                        p = doc.add_paragraph(line, style='List Bullet')
                    else:
                        p = doc.add_paragraph(line)
                    for run in p.runs:
                        run.font.size = Pt(11)
        else:
            p = doc.add_paragraph("No specific applications identified in the process discussion.")
            for run in p.runs:
                run.font.size = Pt(11)
        
        # 2.4 Inputs and Outputs
        doc.add_heading("2.4 INPUTS AND OUTPUTS", level=2)
        
        # Inputs
        if document.inputs:
            p = doc.add_paragraph()
            run = p.add_run("Inputs:")
            run.bold = True
            run.font.size = Pt(11)
            
            for io in document.inputs:
                input_line = f"  ➤ {io.name}"
                if io.description:
                    input_line += f" - {io.description}"
                if io.source:
                    input_line += f" (Source: {io.source})"
                p = doc.add_paragraph(input_line)
                for run in p.runs:
                    run.font.size = Pt(10)
        
        # Outputs
        if document.outputs:
            doc.add_paragraph()
            p = doc.add_paragraph()
            run = p.add_run("Outputs:")
            run.bold = True
            run.font.size = Pt(11)
            
            for io in document.outputs:
                output_line = f"  ➤ {io.name}"
                if io.description:
                    output_line += f" - {io.description}"
                if io.destination:
                    output_line += f" (Destination: {io.destination})"
                p = doc.add_paragraph(output_line)
                for run in p.runs:
                    run.font.size = Pt(10)
        
        if not document.inputs and not document.outputs:
            p = doc.add_paragraph("Inputs and outputs to be documented based on process execution.")
            for run in p.runs:
                run.font.size = Pt(11)
        
        # 2.5 High-Level Process Flow
        doc.add_heading("2.5 HIGH-LEVEL PROCESS FLOW", level=2)
        
        # Add flowchart image if available
        if self._flowchart_path and self._flowchart_path.exists():
            try:
                doc.add_picture(str(self._flowchart_path), width=Inches(6.5))
                last_paragraph = doc.paragraphs[-1]
                last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                
                # Add caption
                caption = doc.add_paragraph()
                caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = caption.add_run("Figure 1: High-Level Process Flow")
                run.italic = True
                run.font.size = Pt(10)
            except Exception as e:
                logger.warning(f"Failed to add flowchart image: {e}")
                p = doc.add_paragraph("[Process flowchart visualization - see separate file]")
                for run in p.runs:
                    run.font.size = Pt(11)
        else:
            p = doc.add_paragraph("[Process flowchart to be generated and inserted here]")
            for run in p.runs:
                run.font.size = Pt(11)
        
        # 2.6 Business Rules
        doc.add_heading("2.6 BUSINESS RULES", level=2)
        
        if document.business_rules:
            for i, rule in enumerate(document.business_rules, 1):
                rule_para = doc.add_paragraph()
                rule_num = rule_para.add_run(f"Rule {i}: ")
                rule_num.bold = True
                rule_num.font.size = Pt(11)
                
                desc = rule_para.add_run(rule.description)
                desc.font.size = Pt(11)
                
                if rule.condition:
                    cond_para = doc.add_paragraph()
                    cond_label = cond_para.add_run("Condition: ")
                    cond_label.bold = True
                    cond_label.font.size = Pt(10)
                    cond_text = cond_para.add_run(rule.condition)
                    cond_text.font.size = Pt(10)
                
                if rule.action:
                    action_para = doc.add_paragraph()
                    action_label = action_para.add_run("Action: ")
                    action_label.bold = True
                    action_label.font.size = Pt(10)
                    action_text = action_para.add_run(rule.action)
                    action_text.font.size = Pt(10)
                
                doc.add_paragraph()
        else:
            p = doc.add_paragraph("N/A")
            for run in p.runs:
                run.font.size = Pt(11)
        
        doc.add_page_break()

    def _add_handling_events(self, document: PDDDocument):
        """Add Handling Events section (Section 3)."""
        doc = self._document
        
        # Section 3 Header
        doc.add_heading("3. HANDLING EVENTS – KNOWN, UNKNOWN, AND OTHER", level=1)
        
        intro = doc.add_paragraph(
            "There are different types of 'Events' that could occur within the processing, "
            "that the Bot may need to handle."
        )
        for run in intro.runs:
            run.font.size = Pt(11)
        
        # 3.1 Known Exceptions
        doc.add_heading("3.1 KNOWN EXCEPTIONS", level=2)
        
        known_intro = doc.add_paragraph(
            "The following table contains process exceptions that this process may encounter:"
        )
        for run in known_intro.runs:
            run.font.size = Pt(11)
        
        if document.process.exceptions:
            # Exceptions table
            table = doc.add_table(rows=1, cols=5)
            table.style = "Table Grid"
            
            # Headers
            headers = ["ID", "Description", "Trigger", "Severity", "Handling Steps"]
            hdr_cells = table.rows[0].cells
            for i, header in enumerate(headers):
                hdr_cells[i].text = header
                for paragraph in hdr_cells[i].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
                        run.font.size = Pt(10)
            
            # Data rows
            for exc in document.process.exceptions:
                row = table.add_row().cells
                row[0].text = exc.id
                row[1].text = exc.description[:100] + "..." if len(exc.description) > 100 else exc.description
                row[2].text = exc.trigger
                row[3].text = exc.severity.value.upper()
                row[4].text = "; ".join(exc.handling_steps[:3]) if exc.handling_steps else "TBD"
                
                for cell in row:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(9)
        else:
            p = doc.add_paragraph("No known exceptions identified in the process discussion.")
            for run in p.runs:
                run.font.size = Pt(11)
        
        # 3.2 Unknown and Other Exceptions
        doc.add_heading("3.2 UNKNOWN AND OTHER EXCEPTIONS", level=2)
        
        unknown_text = """'Unknown Exceptions' are exceptions that might occur during processing, that were expected and therefore not identified previously. These codes will be identified by ERROR_XYZ, and will be documented in the Technical Design Document (TDD)."""
        
        p = doc.add_paragraph(unknown_text)
        for run in p.runs:
            run.font.size = Pt(11)
        
        doc.add_page_break()

    def _add_step_by_step_documentation(self, document: PDDDocument):
        """Add Step-by-Step Process Documentation (Section 4)."""
        doc = self._document
        
        # Section 4 Header
        doc.add_heading("4. STEP-BY-STEP PROCESS DOCUMENTATION", level=1)
        
        # 4.1 Step-by-Step Description
        doc.add_heading("4.1 STEP-BY-STEP DESCRIPTION", level=2)
        
        intro = doc.add_paragraph(
            "The following section provides detailed documentation for each step in the process:"
        )
        for run in intro.runs:
            run.font.size = Pt(11)
        
        doc.add_paragraph()
        
        # Process each step
        for step in document.process.steps:
            self._add_process_step(doc, step)
        
        doc.add_page_break()

    def _add_process_step(self, doc: Document, step: ProcessStep):
        """Add a single process step with proper formatting."""
        # Step heading (e.g., "Step 1")
        step_heading = doc.add_heading(f"Step {step.step_number}", level=3)
        
        # Step Description label and content
        desc_para = doc.add_paragraph()
        desc_label = desc_para.add_run("Step Description: ")
        desc_label.bold = True
        desc_label.font.size = Pt(11)
        
        desc_content = desc_para.add_run(step.description)
        desc_content.font.size = Pt(11)
        
        # Additional details in a table format
        details = []
        if step.actor:
            details.append(("Actor", step.actor))
        if step.application:
            details.append(("Application", step.application))
        if step.expected_result:
            details.append(("Expected Result", step.expected_result))
        if step.estimated_time:
            details.append(("Estimated Time", step.estimated_time))
        
        if details:
            table = doc.add_table(rows=0, cols=2)
            table.style = "Light Grid Accent 1"
            
            for label, value in details:
                row = table.add_row().cells
                row[0].text = label
                row[1].text = value
                
                # Format
                for paragraph in row[0].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
                        run.font.size = Pt(10)
                for paragraph in row[1].paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)
        
        # Substeps / Instructions
        if step.instructions:
            substep_para = doc.add_paragraph()
            substep_label = substep_para.add_run("Substep: ")
            substep_label.bold = True
            substep_label.font.size = Pt(11)
            
            for i, instruction in enumerate(step.instructions):
                if i == 0:
                    # First instruction on same line
                    first_inst = substep_para.add_run(instruction)
                    first_inst.font.size = Pt(11)
                else:
                    # Additional instructions as bullet points
                    inst_para = doc.add_paragraph(instruction, style='List Bullet')
                    for run in inst_para.runs:
                        run.font.size = Pt(10)
        
        # Add screenshot if available for this step
        if step.step_number in self._frame_paths:
            frame_path = self._frame_paths[step.step_number]
            if frame_path.exists():
                try:
                    doc.add_paragraph()  # Spacing
                    doc.add_picture(str(frame_path), width=Inches(5.5))
                    last_paragraph = doc.paragraphs[-1]
                    last_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    
                    # Caption
                    caption = doc.add_paragraph()
                    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = caption.add_run(f"Screenshot: Step {step.step_number}")
                    run.italic = True
                    run.font.size = Pt(9)
                except Exception as e:
                    logger.warning(f"Failed to add screenshot for step {step.step_number}: {e}")
        
        # Add spacing between steps
        doc.add_paragraph()
        doc.add_paragraph()

    def _add_applications_catalog(self, document: PDDDocument):
        """Add Applications Catalog section."""
        if not document.applications:
            return
            
        doc = self._document
        
        doc.add_heading("APPENDIX A: APPLICATION CATALOG", level=1)
        
        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        
        # Headers
        headers = ["Application Name", "Type", "Description", "Access Details"]
        hdr_cells = table.rows[0].cells
        for i, header in enumerate(headers):
            hdr_cells[i].text = header
            for paragraph in hdr_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.bold = True
                    run.font.size = Pt(10)
        
        # Data
        for app in document.applications:
            row = table.add_row().cells
            row[0].text = app.name
            row[1].text = app.type or "N/A"
            row[2].text = app.description or "N/A"
            row[3].text = app.access_details or "N/A"
            
            for cell in row:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)
        
        doc.add_page_break()

    def _add_io_section(self, document: PDDDocument):
        """Add detailed Inputs/Outputs section."""
        if not document.inputs and not document.outputs:
            return
            
        doc = self._document
        
        doc.add_heading("APPENDIX B: INPUTS & OUTPUTS DETAIL", level=1)
        
        if document.inputs:
            doc.add_heading("Inputs", level=2)
            
            table = doc.add_table(rows=1, cols=5)
            table.style = "Table Grid"
            
            headers = ["Name", "Type", "Source", "Format", "Required"]
            hdr_cells = table.rows[0].cells
            for i, header in enumerate(headers):
                hdr_cells[i].text = header
                for paragraph in hdr_cells[i].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
                        run.font.size = Pt(10)
            
            for io in document.inputs:
                row = table.add_row().cells
                row[0].text = io.name
                row[1].text = io.io_type.value
                row[2].text = io.source or "N/A"
                row[3].text = io.format or "N/A"
                row[4].text = "Yes" if io.required else "No"
                
                for cell in row:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(10)
        
        if document.outputs:
            doc.add_heading("Outputs", level=2)
            
            table = doc.add_table(rows=1, cols=5)
            table.style = "Table Grid"
            
            headers = ["Name", "Type", "Destination", "Format", "Required"]
            hdr_cells = table.rows[0].cells
            for i, header in enumerate(headers):
                hdr_cells[i].text = header
                for paragraph in hdr_cells[i].paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
                        run.font.size = Pt(10)
            
            for io in document.outputs:
                row = table.add_row().cells
                row[0].text = io.name
                row[1].text = io.io_type.value
                row[2].text = io.destination or "N/A"
                row[3].text = io.format or "N/A"
                row[4].text = "Yes" if io.required else "No"
                
                for cell in row:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(10)
        
        doc.add_page_break()

    def _add_business_rules_section(self, document: PDDDocument):
        """Add detailed Business Rules section."""
        if not document.business_rules:
            return
            
        doc = self._document
        
        doc.add_heading("APPENDIX C: BUSINESS RULES DETAIL", level=1)
        
        table = doc.add_table(rows=1, cols=4)
        table.style = "Table Grid"
        
        # Headers
        headers = ["Rule ID", "Description", "Condition", "Action"]
        hdr_cells = table.rows[0].cells
        for i, header in enumerate(headers):
            hdr_cells[i].text = header
            for paragraph in hdr_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.bold = True
                    run.font.size = Pt(10)
        
        # Data
        for rule in document.business_rules:
            row = table.add_row().cells
            row[0].text = rule.id
            row[1].text = rule.description
            row[2].text = rule.condition or "N/A"
            row[3].text = rule.action or "N/A"
            
            for cell in row:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.font.size = Pt(10)

    def _generate_process_summary(self, document: PDDDocument) -> str:
        """Generate a professional process summary."""
        steps_count = len(document.process.steps)
        apps_count = len(document.applications)
        decisions_count = len(document.process.decisions)
        exceptions_count = len(document.process.exceptions)
        
        summary = f"""This process consists of {steps_count} steps and involves {apps_count} applications.

The process includes {decisions_count} decision points and {exceptions_count} known exceptions that need to be handled.

Process Overview:
"""
        
        for i, step in enumerate(document.process.steps[:5], 1):
            summary += f"{i}. {step.title}\n"
        
        if steps_count > 5:
            summary += f"... and {steps_count - 5} additional steps\n"
        
        if document.applications:
            summary += f"\nApplications: {', '.join(app.name for app in document.applications)}"
        
        return summary
