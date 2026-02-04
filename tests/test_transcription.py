# tests/test_transcription.py
"""Tests for transcription module."""

import pytest

from src.transcription.transcriber import WhisperTranscriber, TranscriptionResult, TranscriptionSegment
from src.transcription.diarizer import SpeakerDiarizer, DiarizationResult, SpeakerSegment
from src.transcription.aligner import WordAligner, WordAlignment


class TestTranscriptionSegment:
    """Test transcription segment."""

    def test_creation(self):
        segment = TranscriptionSegment(
            start=0.0,
            end=1.0,
            text="Hello world",
        )
        assert segment.start == 0.0
        assert segment.duration == 1.0


class TestTranscriptionResult:
    """Test transcription result."""

    def test_full_text(self):
        segments = [
            TranscriptionSegment(start=0, end=1, text="Hello"),
            TranscriptionSegment(start=1, end=2, text="world"),
        ]
        result = TranscriptionResult(
            segments=segments,
            language="en",
            duration=2.0,
        )
        assert result.text == "Hello world"


class TestWordAligner:
    """Test word aligner."""

    def test_align_segment(self):
        aligner = WordAligner()
        words = aligner.align_segment(
            text="hello world",
            segment_start=0.0,
            segment_end=2.0,
        )
        assert len(words) == 2
        assert words[0].word == "hello"
        assert words[1].word == "world"

    def test_find_word_at_time(self):
        aligner = WordAligner()
        words = [
            WordAlignment(word="hello", start=0.0, end=1.0),
            WordAlignment(word="world", start=1.0, end=2.0),
        ]
        found = aligner.find_word_at_time(words, 0.5)
        assert found is not None
        assert found.word == "hello"


class TestSpeakerSegment:
    """Test speaker segment."""

    def test_creation(self):
        segment = SpeakerSegment(
            speaker="SPEAKER_00",
            start=0.0,
            end=5.0,
        )
        assert segment.speaker == "SPEAKER_00"
        assert segment.duration == 5.0


class TestDiarizationResult:
    """Test diarization result."""

    def test_speakers(self):
        segments = [
            SpeakerSegment(speaker="A", start=0, end=1),
            SpeakerSegment(speaker="B", start=1, end=2),
            SpeakerSegment(speaker="A", start=2, end=3),
        ]
        result = DiarizationResult(
            segments=segments,
            num_speakers=2,
            duration=3.0,
        )
        assert set(result.speakers) == {"A", "B"}
