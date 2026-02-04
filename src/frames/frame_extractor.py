# src/frames/frame_extractor.py
"""
Screenshot extraction from video files.

Extracts relevant frames from video recordings for documentation.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

from ..core.exceptions import FrameExtractionError
from ..core.logger import get_logger

logger = get_logger(__name__)


class FrameExtractor:
    """Extract frames from video files."""

    def __init__(
        self,
        target_width: int = 1280,
        target_height: int = 720,
        quality: int = 95,
    ):
        """
        Initialize frame extractor.

        Args:
            target_width: Target frame width
            target_height: Target frame height
            quality: JPEG quality (0-100)
        """
        self.target_width = target_width
        self.target_height = target_height
        self.quality = quality

    def extract_at_timestamp(
        self,
        video_path: Union[str, Path],
        timestamp: float,
        output_path: Optional[Union[str, Path]] = None,
    ) -> Path:
        """
        Extract frame at specific timestamp.

        Args:
            video_path: Path to video file
            timestamp: Timestamp in seconds
            output_path: Optional output path

        Returns:
            Path to extracted frame
        """
        video_path = Path(video_path)

        if not video_path.exists():
            raise FrameExtractionError(
                message=f"Video file not found: {video_path}",
            )

        if output_path is None:
            output_path = video_path.parent / f"frame_{timestamp:.3f}.jpg"
        else:
            output_path = Path(output_path)

        cap = cv2.VideoCapture(str(video_path))

        if not cap.isOpened():
            raise FrameExtractionError(
                message=f"Could not open video: {video_path}",
            )

        try:
            # Seek to timestamp
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_number = int(timestamp * fps)
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_number)

            # Read frame
            ret, frame = cap.read()

            if not ret:
                raise FrameExtractionError(
                    message=f"Could not read frame at {timestamp}s",
                )

            # Process and save
            frame = self._process_frame(frame)
            self._save_frame(frame, output_path)

            logger.debug(f"Extracted frame at {timestamp}s: {output_path.name}")
            return output_path

        finally:
            cap.release()

    def extract_at_timestamps(
        self,
        video_path: Union[str, Path],
        timestamps: List[float],
        output_dir: Union[str, Path],
        prefix: str = "frame",
    ) -> List[Path]:
        """
        Extract frames at multiple timestamps.

        Args:
            video_path: Path to video file
            timestamps: List of timestamps in seconds
            output_dir: Output directory
            prefix: Filename prefix

        Returns:
            List of extracted frame paths
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        paths = []
        for i, timestamp in enumerate(timestamps):
            output_path = output_dir / f"{prefix}_{i:04d}_{timestamp:.3f}.jpg"
            try:
                path = self.extract_at_timestamp(video_path, timestamp, output_path)
                paths.append(path)
            except FrameExtractionError as e:
                logger.warning(f"Failed to extract frame at {timestamp}s: {e}")

        return paths

    def extract_interval(
        self,
        video_path: Union[str, Path],
        interval: float = 30.0,
        output_dir: Union[str, Path] = None,
        prefix: str = "frame",
    ) -> List[Path]:
        """
        Extract frames at regular intervals.

        Args:
            video_path: Path to video file
            interval: Interval in seconds
            output_dir: Output directory
            prefix: Filename prefix

        Returns:
            List of extracted frame paths
        """
        video_path = Path(video_path)

        if output_dir is None:
            output_dir = video_path.parent / "frames"

        # Get video duration
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise FrameExtractionError(
                message=f"Could not open video: {video_path}",
            )

        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = total_frames / fps if fps > 0 else 0
        cap.release()

        # Generate timestamps
        timestamps = []
        current = 0.0
        while current < duration:
            timestamps.append(current)
            current += interval

        logger.info(f"Extracting {len(timestamps)} frames at {interval}s intervals")

        return self.extract_at_timestamps(
            video_path=video_path,
            timestamps=timestamps,
            output_dir=output_dir,
            prefix=prefix,
        )

    def extract_for_steps(
        self,
        video_path: Union[str, Path],
        steps: List[Dict[str, Any]],
        output_dir: Union[str, Path],
    ) -> Dict[int, Path]:
        """
        Extract frames for process steps.

        Args:
            video_path: Path to video file
            steps: List of process steps with timestamps
            output_dir: Output directory

        Returns:
            Mapping of step number to frame path
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        frames: Dict[int, Path] = {}
        for step in steps:
            step_number = step.get("step_number")
            timestamp = step.get("timestamp")

            if timestamp is None:
                continue

            output_path = output_dir / f"step_{step_number:03d}.jpg"

            try:
                path = self.extract_at_timestamp(video_path, timestamp, output_path)
                frames[step_number] = path
            except FrameExtractionError as e:
                logger.warning(f"Failed to extract frame for step {step_number}: {e}")

        return frames

    def _process_frame(self, frame: np.ndarray) -> np.ndarray:
        """Process frame (resize, enhance)."""
        # Resize if needed
        if frame.shape[1] != self.target_width or frame.shape[0] != self.target_height:
            frame = cv2.resize(
                frame,
                (self.target_width, self.target_height),
                interpolation=cv2.INTER_LANCZOS4,
            )

        # Enhance contrast slightly
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        enhanced = cv2.merge([l, a, b])
        frame = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)

        return frame

    def _save_frame(
        self,
        frame: np.ndarray,
        output_path: Path,
    ) -> None:
        """Save frame to file."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        encode_params = [cv2.IMWRITE_JPEG_QUALITY, self.quality]
        success = cv2.imwrite(str(output_path), frame, encode_params)

        if not success:
            raise FrameExtractionError(
                message=f"Failed to save frame to {output_path}",
            )

    def get_video_info(self, video_path: Union[str, Path]) -> Dict[str, Any]:
        """
        Get video file information.

        Args:
            video_path: Path to video file

        Returns:
            Dictionary with video info
        """
        video_path = Path(video_path)
        cap = cv2.VideoCapture(str(video_path))

        if not cap.isOpened():
            raise FrameExtractionError(
                message=f"Could not open video: {video_path}",
            )

        try:
            info = {
                "width": int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                "height": int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
                "fps": cap.get(cv2.CAP_PROP_FPS),
                "total_frames": int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                "duration_seconds": 0,
            }

            if info["fps"] > 0:
                info["duration_seconds"] = info["total_frames"] / info["fps"]

            return info

        finally:
            cap.release()