# src/flowchart/renderer.py
"""
Flowchart rendering using Mermaid CLI.

Renders Mermaid diagrams to PNG/SVG images.
"""

import subprocess
from pathlib import Path
from typing import Optional, Union

from ..core.exceptions import FlowchartRenderError
from ..core.logger import get_logger

logger = get_logger(__name__)


class FlowchartRenderer:
    """Render Mermaid diagrams to images."""

    def __init__(
        self,
        mermaid_cli_path: str = "mmdc",
        puppeteer_config: Optional[str] = None,
    ):
        """
        Initialize flowchart renderer.

        Args:
            mermaid_cli_path: Path to mermaid-cli (mmdc)
            puppeteer_config: Optional Puppeteer configuration file
        """
        self.mermaid_cli_path = mermaid_cli_path
        self.puppeteer_config = puppeteer_config

    def render(
        self,
        mermaid_code: str,
        output_path: Union[str, Path],
        format: str = "png",
        width: int = 1200,
        height: int = 800,
        background: str = "white",
    ) -> Path:
        """
        Render Mermaid code to image.

        Args:
            mermaid_code: Mermaid diagram code
            output_path: Output image path
            format: Output format (png, svg, pdf)
            width: Output width
            height: Output height
            background: Background color

        Returns:
            Path to rendered image
        """
        output_path = Path(output_path)
        
        # Create temporary mmd file
        temp_mmd = output_path.with_suffix(".mmd")
        
        try:
            # Write mermaid code
            with open(temp_mmd, "w", encoding="utf-8") as f:
                f.write(mermaid_code)

            # Build command
            cmd = [
                self.mermaid_cli_path,
                "-i", str(temp_mmd),
                "-o", str(output_path),
                "-b", background,
                "-w", str(width),
                "-H", str(height),
            ]

            if format:
                cmd.extend(["-e", format])

            if self.puppeteer_config:
                cmd.extend(["-p", self.puppeteer_config])

            # Run mermaid-cli
            logger.info(f"Rendering flowchart to {output_path}")
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
            )

            if not output_path.exists():
                raise FlowchartRenderError(
                    message="Output file was not created",
                    context={"output_path": str(output_path)},
                )

            logger.info(f"Flowchart rendered successfully: {output_path.name}")
            return output_path

        except subprocess.CalledProcessError as e:
            logger.error(f"Mermaid CLI error: {e.stderr}")
            raise FlowchartRenderError(
                message=f"Mermaid rendering failed: {e.stderr}",
                context={"return_code": e.returncode},
            )
        except Exception as e:
            logger.error(f"Rendering error: {e}")
            raise FlowchartRenderError(
                message=f"Flowchart rendering failed: {e}",
            )
        finally:
            # Clean up temp file
            if temp_mmd.exists():
                temp_mmd.unlink()

    def render_file(
        self,
        mermaid_file: Union[str, Path],
        output_path: Union[str, Path],
        format: str = "png",
    ) -> Path:
        """
        Render Mermaid file to image.

        Args:
            mermaid_file: Path to .mmd file
            output_path: Output image path
            format: Output format

        Returns:
            Path to rendered image
        """
        mermaid_file = Path(mermaid_file)
        
        if not mermaid_file.exists():
            raise FlowchartRenderError(
                message=f"Mermaid file not found: {mermaid_file}",
            )

        with open(mermaid_file, "r", encoding="utf-8") as f:
            mermaid_code = f.read()

        return self.render(
            mermaid_code=mermaid_code,
            output_path=output_path,
            format=format,
        )

    @staticmethod
    def check_mermaid_cli() -> bool:
        """Check if Mermaid CLI is installed."""
        try:
            result = subprocess.run(
                ["mmdc", "--version"],
                capture_output=True,
                text=True,
            )
            return result.returncode == 0
        except FileNotFoundError:
            return False

    @staticmethod
    def install_mermaid_cli() -> None:
        """Install Mermaid CLI using npm."""
        logger.info("Installing Mermaid CLI...")
        
        try:
            subprocess.run(
                ["npm", "install", "-g", "@mermaid-js/mermaid-cli"],
                capture_output=True,
                text=True,
                check=True,
            )
            logger.info("Mermaid CLI installed successfully")
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to install Mermaid CLI: {e.stderr}")
            raise FlowchartRenderError(
                message=f"Failed to install Mermaid CLI: {e.stderr}",
            )
