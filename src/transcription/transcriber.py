# src/transcription/transcriber.py
"""
Speech transcription using Faster-Whisper.

Provides high-quality transcription with word-level timestamps and
speaker-aware segmentation.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Union

from faster_whisper import WhisperModel

from ..core.exceptions import TranscriptionError
from ..core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class TranscriptionSegment:
    """A single transcription segment."""

    start: float
    end: float
    text: str
    words: List[Dict[str, Any]] = field(default_factory=list)
    speaker: Optional[str] = None
    confidence: float = 0.0

    @property
    def duration(self) -> float:
        """Get segment duration."""
        return self.end - self.start

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "start": self.start,
            "end": self.end,
            "text": self.text,
            "words": self.words,
            "speaker": self.speaker,
            "confidence": self.confidence,
        }


@dataclass
class TranscriptionResult:
    """Complete transcription result."""

    segments: List[TranscriptionSegment]
    language: str
    duration: float
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def text(self) -> str:
        """Get full transcription text."""
        return " ".join(seg.text for seg in self.segments)

    @property
    def speaker_segments(self) -> Dict[str, List[TranscriptionSegment]]:
        """Get segments grouped by speaker."""
        grouped: Dict[str, List[TranscriptionSegment]] = {}
        for seg in self.segments:
            speaker = seg.speaker or "UNKNOWN"
            if speaker not in grouped:
                grouped[speaker] = []
            grouped[speaker].append(seg)
        return grouped

    def get_segments_for_timerange(
        self, start: float, end: float
    ) -> List[TranscriptionSegment]:
        """Get segments within a time range."""
        return [
            seg for seg in self.segments
            if seg.start >= start and seg.end <= end
        ]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "segments": [seg.to_dict() for seg in self.segments],
            "language": self.language,
            "duration": self.duration,
            "metadata": self.metadata,
            "full_text": self.text,
        }


class WhisperTranscriber:
    """Transcribe audio using Faster-Whisper."""

    def __init__(
        self,
        model_size: str = "large-v3",
        device: str = "cuda",
        compute_type: str = "float16",
        language: Optional[str] = "en",
        beam_size: int = 5,
        best_of: int = 5,
        patience: float = 1.0,
        temperature: float = 0.0,
        condition_on_previous_text: bool = True,
    ):
        """
        Initialize Whisper transcriber.

        Args:
            model_size: Model size (tiny, base, small, medium, large-v1, large-v2, large-v3)
            device: Device to use (cuda, cpu)
            compute_type: Compute type (float16, int8, float32)
            language: Language code (None for auto-detect)
            beam_size: Beam size for decoding
            best_of: Number of candidates when sampling
            patience: Beam search patience factor
            temperature: Sampling temperature
            condition_on_previous_text: Whether to condition on previous text
        """
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.language = language
        self.beam_size = beam_size
        self.best_of = best_of
        self.patience = patience
        self.temperature = temperature
        self.condition_on_previous_text = condition_on_previous_text
        self._model: Optional[WhisperModel] = None

        logger.info(f"Initializing Whisper model: {model_size} on {device}")

    def _get_model(self) -> WhisperModel:
        """Lazy load the Whisper model."""
        if self._model is None:
            try:
                self._model = WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type,
                )
                logger.info("Whisper model loaded successfully")
            except Exception as e:
                logger.error(f"Failed to load Whisper model: {e}")
                raise TranscriptionError(
                    message=f"Failed to load Whisper model: {e}",
                    context={"model_size": self.model_size},
                )
        return self._model

    def transcribe(
        self,
        audio_path: Union[str, Path],
        vad_filter: bool = True,
        vad_parameters: Optional[Dict] = None,
        word_timestamps: bool = True,
    ) -> TranscriptionResult:
        """
        Transcribe audio file.

        Args:
            audio_path: Path to audio file
            vad_filter: Whether to use voice activity detection
            vad_parameters: VAD parameters
            word_timestamps: Whether to include word-level timestamps

        Returns:
            TranscriptionResult with segments and metadata
        """
        audio_path = Path(audio_path)
        
        if not audio_path.exists():
            raise TranscriptionError(
                message=f"Audio file not found: {audio_path}",
                context={"audio_path": str(audio_path)},
            )

        logger.info(f"Transcribing: {audio_path.name}")

        try:
            model = self._get_model()

            # Set default VAD parameters
            if vad_parameters is None:
                vad_parameters = {
                    "min_silence_duration_ms": 500,
                    "max_speech_duration_s": 30,
                }

            # Transcribe
            segments, info = model.transcribe(
                str(audio_path),
                language=self.language,
                beam_size=self.beam_size,
                best_of=self.best_of,
                patience=self.patience,
                temperature=self.temperature,
                condition_on_previous_text=self.condition_on_previous_text,
                vad_filter=vad_filter,
                vad_parameters=vad_parameters,
                word_timestamps=word_timestamps,
            )

            # Process segments
            transcription_segments = []
            for segment in segments:
                words = []
                if segment.words:
                    words = [
                        {
                            "word": word.word,
                            "start": word.start,
                            "end": word.end,
                            "confidence": word.probability,
                        }
                        for word in segment.words
                    ]

                transcription_segments.append(
                    TranscriptionSegment(
                        start=segment.start,
                        end=segment.end,
                        text=segment.text.strip(),
                        words=words,
                        confidence=segment.avg_logprob,
                    )
                )

            result = TranscriptionResult(
                segments=transcription_segments,
                language=info.language,
                duration=info.duration,
                metadata={
                    "model": self.model_size,
                    "device": self.device,
                    "language_probability": info.language_probability,
                },
            )

            logger.info(
                f"Transcription complete: {len(result.segments)} segments, "
                f"language: {result.language}"
            )

            return result

        except Exception as e:
            logger.error(f"Transcription failed: {e}")
            raise TranscriptionError(
                message=f"Transcription failed: {e}",
                context={"audio_path": str(audio_path)},
            )

    def transcribe_with_speakers(
        self,
        audio_path: Union[str, Path],
        speaker_segments: List[Dict[str, Any]],
    ) -> TranscriptionResult:
        """
        Transcribe with pre-identified speaker segments.

        Args:
            audio_path: Path to audio file
            speaker_segments: List of speaker segments with speaker labels

        Returns:
            TranscriptionResult with speaker labels
        """
        # First transcribe normally
        result = self.transcribe(audio_path)

        # Assign speakers based on time overlap
        for seg in result.segments:
            # Find the speaker for this segment
            for speaker_seg in speaker_segments:
                # Check for time overlap
                if (
                    seg.start < speaker_seg["end"]
                    and seg.end > speaker_seg["start"]
                ):
                    seg.speaker = speaker_seg.get("speaker", "UNKNOWN")
                    break

        return result

    def transcribe_batch(
        self,
        audio_paths: List[Union[str, Path]],
    ) -> Iterator[TranscriptionResult]:
        """
        Transcribe multiple audio files.

        Args:
            audio_paths: List of audio file paths

        Yields:
            TranscriptionResult for each file
        """
        for audio_path in audio_paths:
            try:
                yield self.transcribe(audio_path)
            except TranscriptionError as e:
                logger.error(f"Failed to transcribe {audio_path}: {e}")
                # Yield empty result on error
                yield TranscriptionResult(
                    segments=[],
                    language="unknown",
                    duration=0.0,
                    metadata={"error": str(e)},
                )
