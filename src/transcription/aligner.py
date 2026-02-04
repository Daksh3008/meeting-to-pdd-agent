# src/transcription/aligner.py
"""
Word-level timestamp alignment for transcription.

Provides precise word-level timing information by aligning
transcribed words with audio timestamps.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from ..core.exceptions import AlignmentError
from ..core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class WordAlignment:
    """Aligned word with precise timing."""

    word: str
    start: float
    end: float
    confidence: float = 0.0

    @property
    def duration(self) -> float:
        """Get word duration."""
        return self.end - self.start

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "word": self.word,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
        }


class WordAligner:
    """Align words with precise timestamps."""

    def __init__(self):
        """Initialize word aligner."""
        pass

    def align_segment(
        self,
        text: str,
        segment_start: float,
        segment_end: float,
        words: Optional[List[Dict[str, Any]]] = None,
    ) -> List[WordAlignment]:
        """
        Align words within a segment.

        Args:
            text: Transcribed text
            segment_start: Segment start time
            segment_end: Segment end time
            words: Optional pre-aligned words from Whisper

        Returns:
            List of aligned words
        """
        if words:
            # Use pre-aligned words from Whisper
            return [
                WordAlignment(
                    word=w["word"],
                    start=w["start"],
                    end=w["end"],
                    confidence=w.get("confidence", 0.0),
                )
                for w in words
            ]

        # Estimate word timings based on segment duration
        word_list = text.split()
        if not word_list:
            return []

        segment_duration = segment_end - segment_start
        avg_word_duration = segment_duration / len(word_list)

        aligned_words = []
        current_time = segment_start

        for word in word_list:
            word_duration = avg_word_duration * self._estimate_word_length_factor(word)
            
            aligned_words.append(
                WordAlignment(
                    word=word,
                    start=current_time,
                    end=current_time + word_duration,
                    confidence=0.5,  # Estimated alignment has lower confidence
                )
            )
            current_time += word_duration

        return aligned_words

    def align_transcription(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[List[WordAlignment]]:
        """
        Align all words in a transcription.

        Args:
            segments: List of transcription segments

        Returns:
            List of word alignments per segment
        """
        aligned_segments = []

        for segment in segments:
            words = segment.get("words", [])
            aligned = self.align_segment(
                text=segment["text"],
                segment_start=segment["start"],
                segment_end=segment["end"],
                words=words if words else None,
            )
            aligned_segments.append(aligned)

        return aligned_segments

    def find_word_at_time(
        self,
        aligned_words: List[WordAlignment],
        timestamp: float,
    ) -> Optional[WordAlignment]:
        """
        Find the word at a specific timestamp.

        Args:
            aligned_words: List of aligned words
            timestamp: Time to search for

        Returns:
            Word at timestamp or None
        """
        for word in aligned_words:
            if word.start <= timestamp <= word.end:
                return word
        return None

    def find_words_in_range(
        self,
        aligned_words: List[WordAlignment],
        start_time: float,
        end_time: float,
    ) -> List[WordAlignment]:
        """
        Find words within a time range.

        Args:
            aligned_words: List of aligned words
            start_time: Start of range
            end_time: End of range

        Returns:
            Words within the range
        """
        return [
            word for word in aligned_words
            if word.start >= start_time and word.end <= end_time
        ]

    def get_phrase_timing(
        self,
        aligned_words: List[WordAlignment],
        phrase: str,
    ) -> Optional[Tuple[float, float]]:
        """
        Get timing for a specific phrase.

        Args:
            aligned_words: List of aligned words
            phrase: Phrase to find

        Returns:
            Tuple of (start, end) times or None
        """
        phrase_words = phrase.lower().split()
        if not phrase_words:
            return None

        # Search for phrase in aligned words
        for i in range(len(aligned_words) - len(phrase_words) + 1):
            window = aligned_words[i:i + len(phrase_words)]
            window_text = " ".join(w.word.lower() for w in window)
            
            if window_text == phrase.lower():
                return (window[0].start, window[-1].end)

        return None

    def _estimate_word_length_factor(self, word: str) -> float:
        """
        Estimate relative duration factor for a word.

        Args:
            word: Word to estimate

        Returns:
            Duration factor (1.0 = average)
        """
        # Longer words take more time
        length = len(word)
        
        if length <= 2:
            return 0.7
        elif length <= 4:
            return 0.9
        elif length <= 7:
            return 1.0
        elif length <= 10:
            return 1.2
        else:
            return 1.4

    def create_word_level_transcript(
        self,
        aligned_segments: List[List[WordAlignment]],
    ) -> str:
        """
        Create a word-level transcript with timestamps.

        Args:
            aligned_segments: List of aligned word lists per segment

        Returns:
            Formatted transcript
        """
        lines = []
        
        for segment_words in aligned_segments:
            for word in segment_words:
                timestamp = self._format_timestamp(word.start)
                lines.append(f"[{timestamp}] {word.word}")

        return "\n".join(lines)

    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds as HH:MM:SS.mmm."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def merge_transcription_diarization(
    transcription_result: Dict[str, Any],
    diarization_result: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    Merge transcription and diarization results.

    Args:
        transcription_result: Transcription result
        diarization_result: Diarization result

    Returns:
        Merged segments with speaker labels
    """
    trans_segments = transcription_result.get("segments", [])
    dia_segments = diarization_result.get("segments", [])

    merged = []

    for trans_seg in trans_segments:
        seg_start = trans_seg["start"]
        seg_end = trans_seg["end"]

        # Find best matching speaker
        best_speaker = "UNKNOWN"
        max_overlap = 0.0

        for dia_seg in dia_segments:
            # Calculate overlap
            overlap_start = max(seg_start, dia_seg["start"])
            overlap_end = min(seg_end, dia_seg["end"])
            overlap = max(0, overlap_end - overlap_start)

            if overlap > max_overlap:
                max_overlap = overlap
                best_speaker = dia_seg["speaker"]

        # Create merged segment
        merged_seg = {
            **trans_seg,
            "speaker": best_speaker,
            "speaker_confidence": max_overlap / (seg_end - seg_start) if seg_end > seg_start else 0,
        }
        merged.append(merged_seg)

    return merged
