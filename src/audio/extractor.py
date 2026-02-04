# src/audio/extractor.py
"""
Audio extraction from video files.

Extracts audio tracks from video files using FFmpeg with support for
various formats and quality settings.
"""

import subprocess
from pathlib import Path
from typing import Optional, Union

from pydub import AudioSegment

from ..core.exceptions import AudioExtractionError
from ..core.logger import get_logger

logger = get_logger(__name__)


def get_ffmpeg_path() -> str:
    """Get ffmpeg executable path."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


class AudioExtractor:
    """Extract audio from video files."""

    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        format: str = "wav",
    ):
        """
        Initialize audio extractor.

        Args:
            sample_rate: Target sample rate in Hz
            channels: Number of audio channels (1=mono, 2=stereo)
            format: Output audio format
        """
        self.sample_rate = sample_rate
        self.channels = channels
        self.format = format
        self.ffmpeg_path = get_ffmpeg_path()

    def extract(
        self,
        video_path: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> Path:
        """
        Extract audio from video file.

        Args:
            video_path: Path to input video file
            output_path: Optional output path (auto-generated if not provided)

        Returns:
            Path to extracted audio file

        Raises:
            AudioExtractionError: If extraction fails
        """
        video_path = Path(video_path).resolve()

        if not video_path.exists():
            raise AudioExtractionError(
                message=f"Video file not found: {video_path}",
                context={"video_path": str(video_path)},
            )

        # Auto-generate output path if not provided
        if output_path is None:
            output_path = video_path.with_suffix(f".extracted.{self.format}")
        else:
            output_path = Path(output_path).resolve()

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info(f"Extracting audio from {video_path.name}")

        try:
            # Use FFmpeg for extraction
            cmd = [
                self.ffmpeg_path,
                "-y",  # Overwrite output
                "-i", str(video_path),
                "-vn",  # No video
                "-acodec", "pcm_s16le",  # PCM 16-bit little-endian
                "-ar", str(self.sample_rate),
                "-ac", str(self.channels),
                "-f", self.format,
                str(output_path),
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True,
            )

            if not output_path.exists():
                raise AudioExtractionError(
                    message="Output file was not created",
                    context={"video_path": str(video_path)},
                )

            duration = self._get_duration(output_path)
            logger.info(
                f"Audio extracted successfully: {output_path.name} "
                f"({duration:.2f}s, {self.sample_rate}Hz, {self.channels}ch)"
            )

            return output_path

        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg error: {e.stderr}")
            raise AudioExtractionError(
                message=f"FFmpeg extraction failed: {e.stderr}",
                context={
                    "video_path": str(video_path),
                    "return_code": e.returncode,
                },
            )
        except Exception as e:
            logger.error(f"Unexpected error during extraction: {e}")
            raise AudioExtractionError(
                message=f"Audio extraction failed: {e}",
                context={"video_path": str(video_path)},
            )

    def extract_segment(
        self,
        video_path: Union[str, Path],
        start_time: float,
        end_time: float,
        output_path: Optional[Union[str, Path]] = None,
    ) -> Path:
        """
        Extract a segment of audio from video.

        Args:
            video_path: Path to input video file
            start_time: Start time in seconds
            end_time: End time in seconds
            output_path: Optional output path

        Returns:
            Path to extracted audio segment
        """
        video_path = Path(video_path).resolve()

        if output_path is None:
            output_path = video_path.with_suffix(
                f".segment_{start_time:.0f}_{end_time:.0f}.{self.format}"
            )
        else:
            output_path = Path(output_path).resolve()

        logger.info(f"Extracting audio segment {start_time:.2f}s - {end_time:.2f}s")

        try:
            cmd = [
                self.ffmpeg_path,
                "-y",
                "-i", str(video_path),
                "-vn",
                "-ss", str(start_time),
                "-to", str(end_time),
                "-acodec", "pcm_s16le",
                "-ar", str(self.sample_rate),
                "-ac", str(self.channels),
                "-f", self.format,
                str(output_path),
            ]

            subprocess.run(cmd, capture_output=True, text=True, check=True)

            duration = end_time - start_time
            logger.info(f"Segment extracted: {output_path.name} ({duration:.2f}s)")

            return output_path

        except subprocess.CalledProcessError as e:
            raise AudioExtractionError(
                message=f"Segment extraction failed: {e.stderr}",
                context={
                    "video_path": str(video_path),
                    "start_time": start_time,
                    "end_time": end_time,
                },
            )

    def _get_duration(self, audio_path: Path) -> float:
        """Get audio duration in seconds."""
        try:
            # Use ffprobe to get duration
            cmd = [
                self.ffmpeg_path.replace("ffmpeg", "ffprobe") if "ffmpeg" in self.ffmpeg_path else "ffprobe",
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode == 0 and result.stdout.strip():
                return float(result.stdout.strip())
        except Exception:
            pass

        try:
            audio = AudioSegment.from_file(audio_path)
            return len(audio) / 1000.0
        except Exception:
            return 0.0

    @staticmethod
    def check_ffmpeg() -> bool:
        """Check if FFmpeg is installed and available."""
        try:
            ffmpeg_path = get_ffmpeg_path()
            result = subprocess.run(
                [ffmpeg_path, "-version"],
                capture_output=True,
                text=True,
            )
            return result.returncode == 0
        except FileNotFoundError:
            return False