# src/assembly/image_handler.py
"""
Image embedding in Word documents.

Handles image resizing, positioning, and embedding in docx files.
"""

from pathlib import Path
from typing import Optional, Union

from docx.document import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt
from PIL import Image

from ..core.logger import get_logger

logger = get_logger(__name__)


class ImageHandler:
    """Handle image embedding in Word documents."""

    def __init__(
        self,
        max_width: float = 6.0,  # inches
        max_height: float = 8.0,  # inches
        quality: int = 95,
    ):
        """
        Initialize image handler.

        Args:
            max_width: Maximum image width in inches
            max_height: Maximum image height in inches
            quality: JPEG quality
        """
        self.max_width = max_width
        self.max_height = max_height
        self.quality = quality

    def add_image(
        self,
        document: Document,
        image_path: Union[str, Path],
        caption: Optional[str] = None,
        width: Optional[float] = None,
        height: Optional[float] = None,
        align_center: bool = True,
    ) -> None:
        """
        Add image to document with proper sizing.

        Args:
            document: Word document
            image_path: Path to image file
            caption: Optional caption
            width: Optional width override
            height: Optional height override
            align_center: Whether to center align
        """
        image_path = Path(image_path)

        if not image_path.exists():
            logger.warning(f"Image not found: {image_path}")
            return

        try:
            # Calculate dimensions
            img_width, img_height = self._calculate_dimensions(
                image_path, width, height
            )

            # Add picture
            run = document.add_paragraph().add_run()
            run.add_picture(str(image_path), width=Inches(img_width))

            # Align if needed
            if align_center:
                document.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Add caption
            if caption:
                cap_para = document.add_paragraph()
                cap_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap_run = cap_para.add_run(f"Figure: {caption}")
                cap_run.italic = True
                cap_run.font.size = Pt(10)

        except Exception as e:
            logger.warning(f"Failed to add image {image_path}: {e}")

    def add_images_grid(
        self,
        document: Document,
        image_paths: list,
        columns: int = 2,
        caption_prefix: str = "Screenshot",
    ) -> None:
        """
        Add images in a grid layout.

        Args:
            document: Word document
            image_paths: List of image paths
            columns: Number of columns
            caption_prefix: Caption prefix
        """
        table = document.add_table(rows=0, cols=columns)
        
        row = None
        for i, image_path in enumerate(image_paths):
            # Add new row if needed
            if i % columns == 0:
                row = table.add_row()

            cell = row.cells[i % columns]
            
            # Add image to cell
            try:
                img_width = self.max_width / columns - 0.2
                cell_paragraph = cell.paragraphs[0]
                run = cell_paragraph.add_run()
                run.add_picture(str(image_path), width=Inches(img_width))
                
                # Add caption
                cap_para = cell.add_paragraph()
                cap_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cap_run = cap_para.add_run(f"{caption_prefix} {i + 1}")
                cap_run.italic = True
                cap_run.font.size = Pt(9)

            except Exception as e:
                logger.warning(f"Failed to add image to grid: {e}")
                cell.text = f"[Image error: {e}]"

    def optimize_image(
        self,
        image_path: Union[str, Path],
        output_path: Union[str, Path],
        max_width: int = 1920,
        max_height: int = 1080,
    ) -> Path:
        """
        Optimize image for document embedding.

        Args:
            image_path: Source image path
            output_path: Output path
            max_width: Maximum width
            max_height: Maximum height

        Returns:
            Path to optimized image
        """
        image_path = Path(image_path)
        output_path = Path(output_path)

        try:
            with Image.open(image_path) as img:
                # Convert to RGB if needed
                if img.mode in ("RGBA", "P"):
                    img = img.convert("RGB")

                # Resize if needed
                img.thumbnail((max_width, max_height), Image.LANCZOS)

                # Save with quality
                output_path.parent.mkdir(parents=True, exist_ok=True)
                img.save(output_path, "JPEG", quality=self.quality)

            return output_path

        except Exception as e:
            logger.warning(f"Image optimization failed: {e}")
            # Return original if optimization fails
            return image_path

    def _calculate_dimensions(
        self,
        image_path: Path,
        requested_width: Optional[float],
        requested_height: Optional[float],
    ) -> tuple:
        """Calculate image dimensions for document."""
        # Get original dimensions
        with Image.open(image_path) as img:
            orig_width, orig_height = img.size
            aspect_ratio = orig_width / orig_height

        # Use requested dimensions if provided
        if requested_width:
            return requested_width, requested_width / aspect_ratio
        if requested_height:
            return requested_height * aspect_ratio, requested_height

        # Calculate to fit within max dimensions
        if aspect_ratio > self.max_width / self.max_height:
            # Width limited
            return self.max_width, self.max_width / aspect_ratio
        else:
            # Height limited
            return self.max_height * aspect_ratio, self.max_height
