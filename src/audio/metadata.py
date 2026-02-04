# src/audio/metadata.py
"""
Audio metadata capture and management.

Captures and stores metadata about audio files for tracking and quality control.
"""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from pydub import AudioSegment

from ..core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class AudioMetadata:
    """Metadata for an audio file."""

    # File information
    file_path: Path
    file_size_bytes: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    # Audio properties
    duration_seconds: float = 0.0
    sample_rate: int = 0
    channels: int = 0
    sample_width: int = 0
    frame_rate: int = 0
    
    # Quality metrics
    average_dBFS: float = 0.0
    peak_dBFS: float = 0.0
    
    # Source information
    source_video: Optional[Path] = None
    extraction_method: str = "unknown"
    
    # Processing history
    processing_steps: list = field(default_factory=list)
    
    # Custom attributes
    custom: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary."""
        return {
            "file_path": str(self.file_path),
            "file_size_bytes": self.file_size_bytes,
            "created_at": self.created_at.isoformat(),
            "duration_seconds": self.duration_seconds,
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "sample_width": self.sample_width,
            "frame_rate": self.frame_rate,
            "average_dBFS": self.average_dBFS,
            "peak_dBFS": self.peak_dBFS,
            "source_video": str(self.source_video) if self.source_video else None,
            "extraction_method": self.extraction_method,
            "processing_steps": self.processing_steps,
            "custom": self.custom,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioMetadata":
        """Create metadata from dictionary."""
        return cls(
            file_path=Path(data["file_path"]),
            file_size_bytes=data.get("file_size_bytes", 0),
            created_at=datetime.fromisoformat(data["created_at"]),
            duration_seconds=data.get("duration_seconds", 0.0),
            sample_rate=data.get("sample_rate", 0),
            channels=data.get("channels", 0),
            sample_width=data.get("sample_width", 0),
            frame_rate=data.get("frame_rate", 0),
            average_dBFS=data.get("average_dBFS", 0.0),
            peak_dBFS=data.get("peak_dBFS", 0.0),
            source_video=Path(data["source_video"]) if data.get("source_video") else None,
            extraction_method=data.get("extraction_method", "unknown"),
            processing_steps=data.get("processing_steps", []),
            custom=data.get("custom", {}),
        )

    def add_processing_step(self, step: str, details: Optional[Dict] = None):
        """Add a processing step to history."""
        self.processing_steps.append({
            "step": step,
            "timestamp": datetime.utcnow().isoformat(),
            "details": details or {},
        })

    @property
    def is_stereo(self) -> bool:
        """Check if audio is stereo."""
        return self.channels == 2

    @property
    def is_mono(self) -> bool:
        """Check if audio is mono."""
        return self.channels == 1

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.file_size_bytes / (1024 * 1024)

    @property
    def duration_minutes(self) -> float:
        """Get duration in minutes."""
        return self.duration_seconds / 60


def get_audio_metadata(audio_path: Path, source_video: Optional[Path] = None) -> AudioMetadata:
    """
    Extract metadata from an audio file.

    Args:
        audio_path: Path to audio file
        source_video: Optional source video path

    Returns:
        AudioMetadata object
    """
    audio_path = Path(audio_path)
    
    if not audio_path.exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")

    try:
        audio = AudioSegment.from_file(audio_path)
        
        metadata = AudioMetadata(
            file_path=audio_path,
            file_size_bytes=audio_path.stat().st_size,
            duration_seconds=len(audio) / 1000.0,
            sample_rate=audio.frame_rate,
            channels=audio.channels,
            sample_width=audio.sample_width,
            frame_rate=audio.frame_rate,
            average_dBFS=audio.dBFS,
            peak_dBFS=audio.max_dBFS,
            source_video=source_video,
            extraction_method="ffmpeg",
        )

        logger.debug(f"Extracted metadata for {audio_path.name}")
        return metadata

    except Exception as e:
        logger.error(f"Failed to extract metadata: {e}")
        # Return minimal metadata on error
        return AudioMetadata(
            file_path=audio_path,
            file_size_bytes=audio_path.stat().st_size if audio_path.exists() else 0,
            source_video=source_video,
        )
