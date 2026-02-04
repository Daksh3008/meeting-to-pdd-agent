# tests/test_audio.py
"""Tests for audio processing module."""

import pytest
from pathlib import Path

from src.audio.extractor import AudioExtractor
from src.audio.preprocessor import AudioPreprocessor
from src.audio.metadata import get_audio_metadata


class TestAudioExtractor:
    """Test audio extraction."""

    def test_initialization(self):
        extractor = AudioExtractor()
        assert extractor.sample_rate == 16000
        assert extractor.channels == 1

    def test_check_ffmpeg(self):
        result = AudioExtractor.check_ffmpeg()
        assert isinstance(result, bool)


class TestAudioPreprocessor:
    """Test audio preprocessing."""

    def test_initialization(self):
        preprocessor = AudioPreprocessor()
        assert preprocessor.noise_reduction_strength == 0.5
        assert preprocessor.normalize is True

    def test_analyze_quality(self, tmp_path):
        # Create a dummy audio file for testing
        from pydub import AudioSegment
        
        audio = AudioSegment.silent(duration=1000)
        audio_path = tmp_path / "test.wav"
        audio.export(audio_path, format="wav")
        
        preprocessor = AudioPreprocessor()
        quality = preprocessor.analyze_quality(audio_path)
        
        assert "duration_seconds" in quality
        assert "quality_score" in quality


class TestAudioMetadata:
    """Test audio metadata."""

    def test_get_metadata(self, tmp_path):
        from pydub import AudioSegment
        
        audio = AudioSegment.silent(duration=1000)
        audio_path = tmp_path / "test.wav"
        audio.export(audio_path, format="wav")
        
        metadata = get_audio_metadata(audio_path)
        
        assert metadata.file_path == audio_path
        assert metadata.duration_seconds == 1.0
