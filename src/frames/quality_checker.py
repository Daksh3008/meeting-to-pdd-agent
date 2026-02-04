# src/frames/quality_checker.py
"""
Frame quality detection and scoring.

Evaluates extracted frames for blur, contrast, and overall quality.
"""

from pathlib import Path
from typing import Dict, Union

import cv2
import numpy as np

from ..core.exceptions import FrameQualityError
from ..core.logger import get_logger

logger = get_logger(__name__)


class QualityChecker:
    """Check quality of extracted frames."""

    def __init__(
        self,
        blur_threshold: float = 100.0,
        min_contrast: float = 20.0,
        min_brightness: float = 30.0,
        max_brightness: float = 225.0,
    ):
        """
        Initialize quality checker.

        Args:
            blur_threshold: Laplacian variance threshold for blur detection
            min_contrast: Minimum acceptable contrast
            min_brightness: Minimum acceptable brightness
            max_brightness: Maximum acceptable brightness
        """
        self.blur_threshold = blur_threshold
        self.min_contrast = min_contrast
        self.min_brightness = min_brightness
        self.max_brightness = max_brightness

    def check(self, frame_path: Union[str, Path]) -> Dict[str, any]:
        """
        Check quality of a frame.

        Args:
            frame_path: Path to frame image

        Returns:
            Quality metrics dictionary
        """
        frame_path = Path(frame_path)
        
        if not frame_path.exists():
            raise FrameQualityError(
                message=f"Frame not found: {frame_path}",
            )

        # Load frame
        frame = cv2.imread(str(frame_path))
        if frame is None:
            raise FrameQualityError(
                message=f"Could not load frame: {frame_path}",
            )

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Calculate metrics
        blur_score = self._calculate_blur(gray)
        contrast = self._calculate_contrast(gray)
        brightness = self._calculate_brightness(gray)

        # Determine quality
        is_blurry = blur_score < self.blur_threshold
        is_low_contrast = contrast < self.min_contrast
        is_too_dark = brightness < self.min_brightness
        is_too_bright = brightness > self.max_brightness

        is_good = not (is_blurry or is_low_contrast or is_too_dark or is_too_bright)

        quality_score = self._calculate_overall_score(
            blur_score, contrast, brightness
        )

        return {
            "path": str(frame_path),
            "blur_score": round(blur_score, 2),
            "contrast": round(contrast, 2),
            "brightness": round(brightness, 2),
            "is_blurry": is_blurry,
            "is_low_contrast": is_low_contrast,
            "is_too_dark": is_too_dark,
            "is_too_bright": is_too_bright,
            "is_good": is_good,
            "quality_score": round(quality_score, 2),
        }

    def is_quality_acceptable(
        self,
        frame_path: Union[str, Path],
        min_score: float = 0.3,
    ) -> bool:
        """
        Check if frame quality is acceptable.

        Args:
            frame_path: Path to frame image
            min_score: Minimum quality score

        Returns:
            True if quality is acceptable
        """
        try:
            result = self.check(frame_path)
            return result["quality_score"] >= min_score
        except FrameQualityError:
            return False

    def filter_quality_frames(
        self,
        frame_paths: list,
        min_score: float = 0.3,
    ) -> list:
        """
        Filter to only quality frames.

        Args:
            frame_paths: List of frame paths
            min_score: Minimum quality score

        Returns:
            List of quality frame paths
        """
        quality_frames = []
        
        for path in frame_paths:
            if self.is_quality_acceptable(path, min_score):
                quality_frames.append(path)

        return quality_frames

    def _calculate_blur(self, gray: np.ndarray) -> float:
        """Calculate blur score using Laplacian variance."""
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        return float(laplacian.var())

    def _calculate_contrast(self, gray: np.ndarray) -> float:
        """Calculate contrast (standard deviation)."""
        return float(gray.std())

    def _calculate_brightness(self, gray: np.ndarray) -> float:
        """Calculate average brightness."""
        return float(gray.mean())

    def _calculate_overall_score(
        self,
        blur_score: float,
        contrast: float,
        brightness: float,
    ) -> float:
        """Calculate overall quality score (0-1)."""
        # Normalize blur score (higher is better, but diminishing returns)
        blur_normalized = min(1.0, blur_score / 500.0)

        # Normalize contrast
        contrast_normalized = min(1.0, contrast / 50.0)

        # Normalize brightness (ideal around 128)
        brightness_distance = abs(brightness - 128) / 128
        brightness_normalized = max(0, 1.0 - brightness_distance)

        # Weighted average
        score = (
            blur_normalized * 0.4 +
            contrast_normalized * 0.3 +
            brightness_normalized * 0.3
        )

        return score
