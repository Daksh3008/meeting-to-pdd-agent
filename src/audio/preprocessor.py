# src/audio/preprocessor.py
"""
Audio preprocessing for transcription quality.

Provides noise reduction, normalization, and other audio enhancement
techniques to improve transcription accuracy.
"""

from pathlib import Path
from typing import Optional, Union

import librosa
import noisereduce as nr
import numpy as np
from pydub import AudioSegment

from ..core.exceptions import AudioPreprocessingError
from ..core.logger import get_logger

logger = get_logger(__name__)


class AudioPreprocessor:
    """Preprocess audio for better transcription quality."""

    def __init__(
        self,
        noise_reduction_strength: float = 0.5,
        normalize: bool = True,
        target_db: float = -20.0,
        remove_silence: bool = False,
        silence_threshold: float = -40.0,
        min_silence_length: int = 500,
    ):
        """
        Initialize audio preprocessor.

        Args:
            noise_reduction_strength: Strength of noise reduction (0-1)
            normalize: Whether to normalize audio levels
            target_db: Target dB level for normalization
            remove_silence: Whether to remove silence segments
            silence_threshold: dB threshold for silence detection
            min_silence_length: Minimum silence length in ms
        """
        self.noise_reduction_strength = noise_reduction_strength
        self.normalize = normalize
        self.target_db = target_db
        self.remove_silence = remove_silence
        self.silence_threshold = silence_threshold
        self.min_silence_length = min_silence_length

    def process(
        self,
        audio_path: Union[str, Path],
        output_path: Optional[Union[str, Path]] = None,
    ) -> Path:
        """
        Preprocess audio file.

        Args:
            audio_path: Path to input audio file
            output_path: Optional output path

        Returns:
            Path to processed audio file
        """
        audio_path = Path(audio_path)
        
        if not audio_path.exists():
            raise AudioPreprocessingError(
                message=f"Audio file not found: {audio_path}",
                context={"audio_path": str(audio_path)},
            )

        if output_path is None:
            output_path = audio_path.with_suffix(".processed.wav")
        else:
            output_path = Path(output_path)

        logger.info(f"Preprocessing audio: {audio_path.name}")

        try:
            # Load audio
            audio = AudioSegment.from_file(audio_path)
            original_duration = len(audio) / 1000.0

            # Apply processing steps
            if self.remove_silence:
                audio = self._remove_silence(audio)

            if self.noise_reduction_strength > 0:
                audio = self._reduce_noise(audio)

            if self.normalize:
                audio = self._normalize(audio)

            # Export processed audio
            audio.export(output_path, format="wav")

            final_duration = len(audio) / 1000.0
            logger.info(
                f"Audio preprocessed: {output_path.name} "
                f"({original_duration:.2f}s → {final_duration:.2f}s)"
            )

            return output_path

        except Exception as e:
            logger.error(f"Preprocessing error: {e}")
            raise AudioPreprocessingError(
                message=f"Audio preprocessing failed: {e}",
                context={"audio_path": str(audio_path)},
            )

    def _reduce_noise(self, audio: AudioSegment) -> AudioSegment:
        """Apply noise reduction to audio."""
        try:
            # Convert to numpy array
            samples = np.array(audio.get_array_of_samples())
            
            # Determine if stereo or mono
            if audio.channels == 2:
                # Reshape for stereo
                samples = samples.reshape((-1, 2))
            
            # Apply noise reduction
            reduced_noise = nr.reduce_noise(
                y=samples.astype(np.float32),
                sr=audio.frame_rate,
                prop_decrease=self.noise_reduction_strength,
            )

            # Convert back to audio segment
            if audio.channels == 2:
                reduced_noise = reduced_noise.reshape(-1)
            
            # Ensure proper dtype
            if audio.sample_width == 2:
                reduced_noise = reduced_noise.astype(np.int16)
            elif audio.sample_width == 4:
                reduced_noise = reduced_noise.astype(np.int32)

            reduced_audio = AudioSegment(
                reduced_noise.tobytes(),
                frame_rate=audio.frame_rate,
                sample_width=audio.sample_width,
                channels=audio.channels,
            )

            return reduced_audio

        except Exception as e:
            logger.warning(f"Noise reduction failed, returning original: {e}")
            return audio

    def _normalize(self, audio: AudioSegment) -> AudioSegment:
        """Normalize audio to target dB level."""
        try:
            # Apply gain to reach target dB
            change_in_dB = self.target_db - audio.dBFS
            normalized = audio.apply_gain(change_in_dB)
            return normalized
        except Exception as e:
            logger.warning(f"Normalization failed, returning original: {e}")
            return audio

    def _remove_silence(self, audio: AudioSegment) -> AudioSegment:
        """Remove silence from audio."""
        try:
            from pydub.silence import detect_nonsilent

            # Detect non-silent ranges
            nonsilent_ranges = detect_nonsilent(
                audio,
                min_length=self.min_silence_length,
                silence_thresh=self.silence_threshold,
            )

            if not nonsilent_ranges:
                return audio

            # Concatenate non-silent segments
            segments = [audio[start:end] for start, end in nonsilent_ranges]
            combined = segments[0]
            for segment in segments[1:]:
                combined += segment

            return combined

        except Exception as e:
            logger.warning(f"Silence removal failed, returning original: {e}")
            return audio

    def analyze_quality(self, audio_path: Union[str, Path]) -> dict:
        """
        Analyze audio quality metrics.

        Args:
            audio_path: Path to audio file

        Returns:
            Dictionary with quality metrics
        """
        audio_path = Path(audio_path)
        
        try:
            audio = AudioSegment.from_file(audio_path)
            
            # Basic metrics
            duration = len(audio) / 1000.0
            dBFS = audio.dBFS
            max_dBFS = audio.max_dBFS
            
            # Load with librosa for advanced analysis
            y, sr = librosa.load(audio_path, sr=None)
            
            # Signal-to-noise ratio estimation
            rms = librosa.feature.rms(y=y)[0]
            snr = 20 * np.log10(np.mean(rms) / (np.std(rms) + 1e-10))
            
            # Spectral characteristics
            spectral_centroids = librosa.feature.spectral_centroid(y=y, sr=sr)[0]
            
            return {
                "duration_seconds": duration,
                "sample_rate": sr,
                "channels": audio.channels,
                "average_dBFS": round(dBFS, 2),
                "peak_dBFS": round(max_dBFS, 2),
                "estimated_snr": round(float(snr), 2),
                "spectral_centroid_mean": round(float(np.mean(spectral_centroids)), 2),
                "quality_score": self._calculate_quality_score(dBFS, snr),
            }

        except Exception as e:
            logger.error(f"Quality analysis failed: {e}")
            return {
                "error": str(e),
                "quality_score": 0.0,
            }

    def _calculate_quality_score(self, dbfs: float, snr: float) -> float:
        """Calculate overall quality score (0-1)."""
        # Normalize dBFS (ideal range: -30 to -15)
        dbfs_score = 1.0 - abs(dbfs + 22.5) / 22.5
        dbfs_score = max(0.0, min(1.0, dbfs_score))
        
        # Normalize SNR (ideal: > 20)
        snr_score = min(1.0, snr / 20.0)
        
        # Combined score
        return round((dbfs_score * 0.5 + snr_score * 0.5), 2)
