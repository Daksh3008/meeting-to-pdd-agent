# src/transcription/diarizer.py
"""
Speaker diarization using Pyannote.audio.

Identifies and labels different speakers in audio recordings.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from pyannote.audio import Pipeline

from ..core.exceptions import DiarizationError
from ..core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class SpeakerSegment:
    """A segment attributed to a specific speaker."""

    speaker: str
    start: float
    end: float
    confidence: float = 0.0

    @property
    def duration(self) -> float:
        """Get segment duration."""
        return self.end - self.start

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "speaker": self.speaker,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
        }


@dataclass
class DiarizationResult:
    """Complete diarization result."""

    segments: List[SpeakerSegment]
    num_speakers: int
    duration: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def speakers(self) -> List[str]:
        """Get list of unique speakers."""
        return list(set(seg.speaker for seg in self.segments))

    @property
    def speaker_durations(self) -> Dict[str, float]:
        """Get total speaking time per speaker."""
        durations: Dict[str, float] = {}
        for seg in self.segments:
            if seg.speaker not in durations:
                durations[seg.speaker] = 0.0
            durations[seg.speaker] += seg.duration
        return durations

    def get_segments_for_speaker(self, speaker: str) -> List[SpeakerSegment]:
        """Get all segments for a specific speaker."""
        return [seg for seg in self.segments if seg.speaker == speaker]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "segments": [seg.to_dict() for seg in self.segments],
            "num_speakers": self.num_speakers,
            "speakers": self.speakers,
            "duration": self.duration,
            "speaker_durations": self.speaker_durations,
            "metadata": self.metadata,
        }


class SpeakerDiarizer:
    """Speaker diarization using Pyannote.audio."""

    def __init__(
        self,
        auth_token: str,
        model: str = "pyannote/speaker-diarization-3.1",
        min_speakers: Optional[int] = None,
        max_speakers: Optional[int] = None,
    ):
        """
        Initialize speaker diarizer.

        Args:
            auth_token: HuggingFace authentication token
            model: Pyannote model name
            min_speakers: Minimum number of speakers
            max_speakers: Maximum number of speakers
        """
        self.auth_token = auth_token
        self.model_name = model
        self.min_speakers = min_speakers
        self.max_speakers = max_speakers
        self._pipeline = None

        logger.info(f"Initializing diarization pipeline: {model}")

    def _get_pipeline(self):
        """Lazy load diarization pipeline."""
        if self._pipeline is None:
            try:
                # Try new API first (huggingface_hub >= 0.20.0)
                try:
                    self._pipeline = Pipeline.from_pretrained(
                        self.model_name,
                        token=self.auth_token,
                    )
                    logger.info("Diarization pipeline loaded successfully with new API")
                except TypeError:
                    # Fall back to old API
                    self._pipeline = Pipeline.from_pretrained(
                        self.model_name,
                        use_auth_token=self.auth_token,
                    )
                    logger.info("Diarization pipeline loaded successfully with legacy API")
                    
            except Exception as e:
                logger.error(f"Failed to load diarization pipeline: {e}")
                raise DiarizationError(
                    message=f"Failed to load diarization pipeline: {e}",
                    context={"model": self.model_name},
                )
        return self._pipeline

    def diarize(
        self,
        audio_path: Union[str, Path],
    ) -> DiarizationResult:
        """
        Perform speaker diarization on audio.

        Args:
            audio_path: Path to audio file

        Returns:
            DiarizationResult with speaker segments
        """
        audio_path = Path(audio_path)
        
        if not audio_path.exists():
            raise DiarizationError(
                message=f"Audio file not found: {audio_path}",
                context={"audio_path": str(audio_path)},
            )

        logger.info(f"Diarizing: {audio_path.name}")

        try:
            pipeline = self._get_pipeline()

            # Run diarization
            diarization = pipeline(
                str(audio_path),
                min_speakers=self.min_speakers,
                max_speakers=self.max_speakers,
            )

            # Process results
            segments = []
            for turn, _, speaker in diarization.itertracks(yield_label=True):
                segments.append(
                    SpeakerSegment(
                        speaker=speaker,
                        start=turn.start,
                        end=turn.end,
                        confidence=1.0,  # Pyannote doesn't provide confidence
                    )
                )

            # Get unique speakers
            speakers = list(set(seg.speaker for seg in segments))

            # Calculate duration
            duration = max(seg.end for seg in segments) if segments else 0.0

            result = DiarizationResult(
                segments=segments,
                num_speakers=len(speakers),
                duration=duration,
                metadata={
                    "model": self.model_name,
                    "min_speakers": self.min_speakers,
                    "max_speakers": self.max_speakers,
                },
            )

            logger.info(
                f"Diarization complete: {result.num_speakers} speakers, "
                f"{len(result.segments)} segments"
            )

            return result

        except Exception as e:
            logger.error(f"Diarization failed: {e}")
            raise DiarizationError(
                message=f"Diarization failed: {e}",
                context={"audio_path": str(audio_path)},
            )

    def diarize_with_transcription(
        self,
        audio_path: Union[str, Path],
        transcription_segments: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Diarize and merge with transcription segments.

        Args:
            audio_path: Path to audio file
            transcription_segments: Transcription segments from Whisper

        Returns:
            Segments with speaker labels added
        """
        # Get diarization
        diarization = self.diarize(audio_path)

        # Merge with transcription
        merged_segments = []
        for trans_seg in transcription_segments:
            # Find overlapping speaker segments
            overlapping_speakers = []
            for dia_seg in diarization.segments:
                # Calculate overlap
                overlap_start = max(trans_seg["start"], dia_seg.start)
                overlap_end = min(trans_seg["end"], dia_seg.end)
                overlap_duration = max(0, overlap_end - overlap_start)
                
                if overlap_duration > 0:
                    overlapping_speakers.append({
                        "speaker": dia_seg.speaker,
                        "overlap": overlap_duration,
                    })

            # Assign speaker with maximum overlap
            if overlapping_speakers:
                best_speaker = max(overlapping_speakers, key=lambda x: x["overlap"])
                trans_seg["speaker"] = best_speaker["speaker"]
            else:
                trans_seg["speaker"] = "UNKNOWN"

            merged_segments.append(trans_seg)

        return merged_segments

    def get_speaker_statistics(self, result: DiarizationResult) -> Dict[str, Any]:
        """
        Get statistics about speakers.

        Args:
            result: Diarization result

        Returns:
            Dictionary with speaker statistics
        """
        stats = {
            "total_speakers": result.num_speakers,
            "total_duration": result.duration,
            "speaker_list": result.speakers,
            "speaker_details": {},
        }

        for speaker in result.speakers:
            segments = result.get_segments_for_speaker(speaker)
            total_time = sum(seg.duration for seg in segments)
            segment_count = len(segments)
            avg_segment_duration = total_time / segment_count if segment_count > 0 else 0

            stats["speaker_details"][speaker] = {
                "total_speaking_time": round(total_time, 2),
                "percentage": round((total_time / result.duration) * 100, 2) if result.duration > 0 else 0,
                "segment_count": segment_count,
                "avg_segment_duration": round(avg_segment_duration, 2),
            }

        return stats