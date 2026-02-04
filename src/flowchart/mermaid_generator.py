# src/flowchart/mermaid_generator.py
"""
Mermaid diagram generation for process flowcharts.

Generates Mermaid flowchart syntax from PDD process data.
"""

from typing import Any, Dict, List, Optional

from ..core.logger import get_logger
from ..extraction.schemas import DecisionPoint, PDDDocument, ProcessStep

logger = get_logger(__name__)


class MermaidGenerator:
    """Generate Mermaid flowcharts from PDD data."""

    def __init__(self):
        """Initialize Mermaid generator."""
        pass

    def generate(
        self,
        document: PDDDocument,
        orientation: str = "TD",
        include_decisions: bool = True,
        include_exceptions: bool = True,
    ) -> str:
        """
        Generate Mermaid flowchart from PDD.

        Args:
            document: PDD document
            orientation: Flowchart orientation (TD, LR, RL, BT)
            include_decisions: Whether to include decision points
            include_exceptions: Whether to include exception handling

        Returns:
            Mermaid flowchart syntax
        """
        lines = [
            f"flowchart {orientation}",
            "",
        ]

        # Add start node
        lines.append('    Start(["Start"])')

        # Track previous node for connections
        prev_node = "Start"

        # Add process steps
        for step in document.process.steps:
            node_id = f"S{step.step_number:03d}"
            node_label = step.title.replace('"', '\\"')
            
            # Choose node shape based on type
            if step.step_type.value == "decision":
                lines.append(f'    {node_id}{{"{node_label}"}}')
            else:
                lines.append(f'    {node_id}["{node_label}"]')

            # Connect from previous
            lines.append(f"    {prev_node} --> {node_id}")
            prev_node = node_id

        # Add decision points
        if include_decisions:
            for decision in document.process.decisions:
                node_id = decision.id
                node_label = decision.description.replace('"', '\\"')[:50]
                
                lines.append(f'    {node_id}{{"{node_label}..."}}')
                lines.append(f'    {prev_node} --> {node_id}')
                
                # Add branches
                true_id = f"{node_id}T"
                false_id = f"{node_id}F"
                
                lines.append(f'    {node_id} -->|Yes| {true_id}["{decision.true_branch[:30]}..."]')
                lines.append(f'    {node_id} -->|No| {false_id}["{decision.false_branch[:30]}..."]')

        # Add end node
        lines.append('    End(["End"])')
        if prev_node != "Start":
            lines.append(f"    {prev_node} --> End")

        # Add subgraph for applications if present
        if document.applications:
            lines.append("")
            lines.append("    subgraph Applications")
            for i, app in enumerate(document.applications):
                app_id = f"APP{i:03d}"
                app_label = app.name.replace('"', '\\"')
                lines.append(f'        {app_id}(("{app_label}"))')
            lines.append("    end")

        return "\n".join(lines)

    def generate_detailed(
        self,
        document: PDDDocument,
    ) -> str:
        """
        Generate detailed Mermaid flowchart with all information.

        Args:
            document: PDD document

        Returns:
            Detailed Mermaid flowchart syntax
        """
        lines = [
            "flowchart TD",
            "",
            "    %% Styling",
            "    classDef process fill:#e1f5ff,stroke:#01579b,stroke-width:2px",
            "    classDef decision fill:#fff8e1,stroke:#ff6f00,stroke-width:2px",
            "    classDef exception fill:#ffebee,stroke:#c62828,stroke-width:2px",
            "    classDef startend fill:#e8f5e9,stroke:#2e7d32,stroke-width:2px",
            "",
        ]

        # Start node
        lines.append('    Start(["Start Process"]):::startend')

        prev_node = "Start"

        # Process steps
        for step in document.process.steps:
            node_id = f"S{step.step_number:03d}"
            
            # Create detailed label
            label_parts = [step.title]
            if step.actor:
                label_parts.append(f"Actor: {step.actor}")
            if step.application:
                label_parts.append(f"App: {step.application}")
            
            node_label = "\\n".join(label_parts).replace('"', '\\"')
            
            lines.append(f'    {node_id}["{node_label}"]:::process')
            lines.append(f"    {prev_node} --> {node_id}")
            
            prev_node = node_id

        # Decision points
        for decision in document.process.decisions:
            node_id = decision.id
            node_label = decision.description.replace('"', '\\"')[:60]
            
            lines.append(f'    {node_id}{{"{node_label}..."}}:::decision')
            lines.append(f'    {prev_node} --> {node_id}')
            
            # Branches
            lines.append(f'    {node_id} -->|True| {node_id}T[\"{decision.true_branch[:40]}\"]')
            lines.append(f'    {node_id} -->|False| {node_id}F[\"{decision.false_branch[:40]}\"]')

        # Exception handling
        if document.process.exceptions:
            lines.append("")
            lines.append("    %% Exception Handling")
            for exc in document.process.exceptions:
                node_id = exc.id
                node_label = f"{exc.description[:50]}..."
                lines.append(f'    {node_id}["{node_label}"]:::exception')

        # End node
        lines.append('    End(["End Process"]):::startend')
        if prev_node != "Start":
            lines.append(f"    {prev_node} --> End")

        return "\n".join(lines)

    def generate_subgraph(
        self,
        steps: List[ProcessStep],
        name: str,
    ) -> str:
        """
        Generate a subgraph for a subset of steps.

        Args:
            steps: List of process steps
            name: Subgraph name

        Returns:
            Mermaid subgraph syntax
        """
        lines = [f"    subgraph {name}"]

        prev_node = None
        for step in steps:
            node_id = f"S{step.step_number:03d}"
            node_label = step.title.replace('"', '\\"')
            
            lines.append(f'        {node_id}["{node_label}"]')
            
            if prev_node:
                lines.append(f"        {prev_node} --> {node_id}")
            
            prev_node = node_id

        lines.append("    end")

        return "\n".join(lines)

    def save(
        self,
        mermaid_code: str,
        output_path: str,
    ) -> None:
        """
        Save Mermaid code to file.

        Args:
            mermaid_code: Mermaid syntax
            output_path: Output file path
        """
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(mermaid_code)
        
        logger.info(f"Mermaid flowchart saved to {output_path}")
