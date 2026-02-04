"""
Graphviz-based flowchart renderer for process visualization.

Generates professional flowcharts using Graphviz DOT language.
"""

from pathlib import Path
from typing import List, Optional, Union
import graphviz
from ..core.logger import get_logger
from ..extraction.schemas import PDDDocument, DecisionPoint, ProcessStep

logger = get_logger(__name__)


class GraphvizFlowchartRenderer:
    """Render flowcharts using Graphviz."""
    
    def __init__(self, output_dir: Union[str, Path] = None):
        """
        Initialize Graphviz flowchart renderer.
        
        Args:
            output_dir: Directory for output images
        """
        self.output_dir = Path(output_dir) if output_dir else Path("data/output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
    def render(
        self,
        document: PDDDocument,
        output_path: Union[str, Path] = None,
        format: str = "png",
        detailed: bool = True
    ) -> Path:
        """
        Render PDD process as a flowchart image.
        
        Args:
            document: PDD document with process steps
            output_path: Output file path (optional)
            format: Output format (png, svg, pdf)
            detailed: Include detailed information
            
        Returns:
            Path to rendered image
        """
        if output_path is None:
            output_path = self.output_dir / f"{document.metadata.title.replace(' ', '_')}_flowchart.{format}"
        else:
            output_path = Path(output_path)
            
        # Create DOT graph
        dot = graphviz.Digraph(
            name='ProcessFlow',
            format=format,
            graph_attr={
                'rankdir': 'TB',
                'bgcolor': 'white',
                'fontname': 'Arial',
                'fontsize': '12',
                'splines': 'ortho',
                'nodesep': '0.5',
                'ranksep': '1.0',
            },
            node_attr={
                'fontname': 'Arial',
                'fontsize': '10',
                'shape': 'box',
                'style': 'rounded,filled',
                'margin': '0.3,0.2',
            },
            edge_attr={
                'fontname': 'Arial',
                'fontsize': '9',
            }
        )
        
        # Color scheme
        colors = {
            'start': '#90EE90',      # Light green
            'process': '#87CEEB',    # Light blue
            'decision': '#FFD700',   # Gold
            'exception': '#FF6B6B',  # Light red
            'end': '#90EE90',        # Light green
            'substep': '#E6E6FA',    # Lavender
        }
        
        # Add start node
        dot.node('Start', 'START', fillcolor=colors['start'], shape='ellipse', width='1.5', height='0.8')
        
        prev_node = 'Start'
        
        # Add process steps
        steps = document.process.steps
        for i, step in enumerate(steps):
            node_id = f'S{i+1:03d}'
            
            # Create label
            if detailed:
                label_parts = [f"Step {step.step_number}", step.title]
                if step.actor:
                    label_parts.append(f"Actor: {step.actor}")
                if step.application:
                    label_parts.append(f"App: {step.application}")
                label = '\\n'.join(label_parts)
            else:
                label = f"Step {step.step_number}\\n{step.title[:40]}"
            
            # Determine node style based on step type
            if step.step_type.value == 'decision':
                dot.node(node_id, label, fillcolor=colors['decision'], shape='diamond', width='1.2', height='0.8')
            else:
                dot.node(node_id, label, fillcolor=colors['process'], width='2.0', height='0.6')
            
            # Connect from previous
            dot.edge(prev_node, node_id)
            prev_node = node_id
            
            # Add substeps if they exist
            if step.instructions and len(step.instructions) > 0:
                substep_id = f'S{i+1:03d}_sub'
                substep_label = '\\n'.join([f"• {inst[:30]}..." if len(inst) > 30 else f"• {inst}" 
                                           for inst in step.instructions[:3]])
                if len(step.instructions) > 3:
                    substep_label += f"\\n... and {len(step.instructions) - 3} more"
                
                dot.node(substep_id, substep_label, fillcolor=colors['substep'], 
                        shape='note', width='2.0', height='0.8')
                dot.edge(node_id, substep_id, style='dashed', arrowhead='none')
        
        # Add decision points
        if document.process.decisions:
            for j, decision in enumerate(document.process.decisions):
                decision_id = f'D{j+1:03d}'
                label = f"Decision\\n{decision.description[:50]}..." if len(decision.description) > 50 else f"Decision\\n{decision.description}"
                
                dot.node(decision_id, label, fillcolor=colors['decision'], shape='diamond', width='1.5', height='1.0')
                dot.edge(prev_node, decision_id)
                
                # Add true/false branches
                true_id = f'{decision_id}T'
                false_id = f'{decision_id}F'
                
                dot.node(true_id, f"Yes\\n{decision.true_branch[:40]}..." if len(decision.true_branch) > 40 else f"Yes\\n{decision.true_branch}", 
                        fillcolor=colors['process'], width='1.5', height='0.6')
                dot.node(false_id, f"No\\n{decision.false_branch[:40]}..." if len(decision.false_branch) > 40 else f"No\\n{decision.false_branch}", 
                        fillcolor=colors['exception'], width='1.5', height='0.6')
                
                dot.edge(decision_id, true_id, label='Yes', color='green')
                dot.edge(decision_id, false_id, label='No', color='red')
                
                prev_node = true_id  # Continue from true branch
        
        # Add exception handling nodes
        if document.process.exceptions:
            for k, exc in enumerate(document.process.exceptions):
                exc_id = f'E{k+1:03d}'
                label = f"Exception\\n{exc.description[:40]}..." if len(exc.description) > 40 else f"Exception\\n{exc.description}"
                
                dot.node(exc_id, label, fillcolor=colors['exception'], shape='octagon', width='1.8', height='0.6')
                # Connect exceptions from relevant nodes (simplified - connect from last process node)
                if steps:
                    last_step_id = f'S{len(steps):03d}'
                    dot.edge(last_step_id, exc_id, style='dotted', color='red', constraint='false')
        
        # Add end node
        dot.node('End', 'END', fillcolor=colors['end'], shape='ellipse', width='1.5', height='0.8')
        dot.edge(prev_node, 'End')
        
        # Add legend
        with dot.subgraph(name='cluster_legend') as legend:
            legend.attr(label='Legend', style='rounded', color='gray', bgcolor='#F5F5F5')
            legend.node('L_start', 'Start/End', fillcolor=colors['start'], shape='ellipse', width='1.2', height='0.5')
            legend.node('L_process', 'Process Step', fillcolor=colors['process'], width='1.2', height='0.5')
            legend.node('L_decision', 'Decision', fillcolor=colors['decision'], shape='diamond', width='1.0', height='0.6')
            legend.node('L_exception', 'Exception', fillcolor=colors['exception'], shape='octagon', width='1.2', height='0.5')
            legend.node('L_substep', 'Substep Details', fillcolor=colors['substep'], shape='note', width='1.2', height='0.5')
        
        # Render
        try:
            dot.render(str(output_path.with_suffix('')), cleanup=True, format=format)
            logger.info(f"Graphviz flowchart rendered: {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Failed to render Graphviz flowchart: {e}")
            # Try SVG as fallback
            try:
                svg_path = output_path.with_suffix('.svg')
                dot.render(str(svg_path.with_suffix('')), cleanup=True, format='svg')
                logger.info(f"SVG flowchart rendered as fallback: {svg_path}")
                return svg_path
            except Exception as e2:
                logger.error(f"Failed to render SVG fallback: {e2}")
                raise


class PlantUMLRenderer:
    """Alternative flowchart renderer using PlantUML syntax."""
    
    def __init__(self, output_dir: Union[str, Path] = None):
        """Initialize PlantUML renderer."""
        self.output_dir = Path(output_dir) if output_dir else Path("data/output")
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def generate_code(self, document: PDDDocument) -> str:
        """
        Generate PlantUML activity diagram code.
        
        Args:
            document: PDD document
            
        Returns:
            PlantUML code string
        """
        lines = [
            "@startuml",
            "skinparam backgroundColor #FEFECE",
            "skinparam activity {",
            "    BackgroundColor<<Process>> #87CEEB",
            "    BackgroundColor<<Decision>> #FFD700",
            "    BackgroundColor<<Exception>> #FF6B6B",
            "    BorderColor black",
            "    ArrowColor black",
            "}",
            "title Process Flow - " + document.metadata.title,
            "",
            "|#LightGreen|Start|",
            "start",
            "",
        ]
        
        # Add steps
        for step in document.process.steps:
            lines.append(f":Step {step.step_number}: {step.title};")
            
            if step.actor:
                lines.append(f"note right: Actor: {step.actor}")
            
            if step.application:
                lines.append(f"note left: App: {step.application}")
            
            if step.instructions:
                lines.append("note right")
                for inst in step.instructions[:3]:
                    lines.append(f"  - {inst[:50]}")
                if len(step.instructions) > 3:
                    lines.append(f"  - ... and {len(step.instructions) - 3} more")
                lines.append("end note")
        
        # Add decisions
        for decision in document.process.decisions:
            lines.append(f"if ({decision.description[:50]}...) then (yes)")
            lines.append(f"  :{decision.true_branch[:40]}...;")
            lines.append("else (no)")
            lines.append(f"  :{decision.false_branch[:40]}...;")
            lines.append("endif")
        
        lines.extend([
            "",
            "|#LightGreen|End|",
            "stop",
            "",
            "@enduml"
        ])
        
        return "\n".join(lines)
    
    def save_code(self, document: PDDDocument, output_path: Union[str, Path] = None) -> Path:
        """
        Save PlantUML code to file.
        
        Args:
            document: PDD document
            output_path: Output file path (optional)
            
        Returns:
            Path to saved file
        """
        if output_path is None:
            output_path = self.output_dir / f"{document.metadata.title.replace(' ', '_')}_flowchart.puml"
        else:
            output_path = Path(output_path)
        
        code = self.generate_code(document)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(code)
        
        logger.info(f"PlantUML code saved: {output_path}")
        return output_path
