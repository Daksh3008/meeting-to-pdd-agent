# config.py
"""
Configuration management for Meeting to PDD Agent.

Uses Pydantic Settings for environment-based configuration with validation.
"""

from pathlib import Path
from typing import List, Optional
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Config(BaseSettings):
    """Application configuration with environment variable support."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # =========================================================================
    # Groq Configuration (Primary LLM - Free 10k requests/day)
    # =========================================================================
    groq_api_key: str = Field(
        default="",
        description="Groq API key",
    )
    groq_model: str = Field(
        default="llama-3.3-70b-versatile",
        description="Groq model name",
    )

    # =========================================================================
    # Google Gemini Configuration (Fallback LLM)
    # =========================================================================
    google_api_key: str = Field(
        default="",
        description="Google API key for Gemini",
    )
    gemini_model: str = Field(
        default="gemini-2.0-flash",
        description="Gemini model name",
    )

    # =========================================================================
    # Ollama Configuration (Local LLM Server)
    # =========================================================================
    ollama_host: Optional[str] = Field(
        default="",
        description="Ollama server host IP address",
    )
    ollama_port: int = Field(
        default=11434,
        description="Ollama server port",
    )
    ollama_model: str = Field(
        default="llama3.1:8b",
        description="Ollama model name",
    )

# =========================================================================
    # LLM Fallback Configuration
    # =========================================================================
    fallback_chain: List[str] = Field(
        default=["ollama", "groq", "gemini"],
        description="LLM provider fallback order",
    )
    llm_timeout: int = Field(
        default=300,
        description="LLM request timeout in seconds",
    )
    llm_max_retries: int = Field(
        default=3,
        description="Maximum LLM retry attempts",
    )

    # =========================================================================
    # Whisper Configuration
    # =========================================================================
    whisper_model: str = Field(
        default="large-v3",
        description="Whisper model size",
    )
    whisper_device: str = Field(
        default="cuda",
        description="Device for Whisper (cuda/cpu)",
    )
    whisper_compute_type: str = Field(
        default="float16",
        description="Compute type for Whisper",
    )
    whisper_language: Optional[str] = Field(
        default="en",
        description="Language code for transcription",
    )
    whisper_batch_size: int = Field(
        default=16,
        description="Batch size for transcription",
    )

    # =========================================================================
    # Speaker Diarization Configuration
    # =========================================================================
    pyannote_auth_token: str = Field(
        default="",
        description="HuggingFace token for Pyannote",
    )
    pyannote_model: str = Field(
        default="pyannote/speaker-diarization-3.1",
        description="Pyannote diarization model",
    )
    min_speakers: Optional[int] = Field(
        default=None,
        description="Minimum number of speakers",
    )
    max_speakers: Optional[int] = Field(
        default=None,
        description="Maximum number of speakers",
    )

    # =========================================================================
    # Audio Processing Configuration
    # =========================================================================
    audio_sample_rate: int = Field(
        default=16000,
        description="Target audio sample rate",
    )
    audio_channels: int = Field(
        default=1,
        description="Audio channels (1=mono, 2=stereo)",
    )
    noise_reduction_strength: float = Field(
        default=0.5,
        description="Noise reduction strength (0-1)",
    )
    normalize_audio: bool = Field(
        default=True,
        description="Normalize audio levels",
    )

    # =========================================================================
    # Frame Extraction Configuration
    # =========================================================================
    frame_sample_interval: int = Field(
        default=30,
        description="Extract frame every N seconds",
    )
    scene_change_threshold: float = Field(
        default=27.0,
        description="Scene change detection threshold",
    )
    min_frame_quality: float = Field(
        default=0.3,
        description="Minimum frame quality score",
    )
    frame_width: int = Field(
        default=1280,
        description="Target frame width",
    )
    frame_height: int = Field(
        default=720,
        description="Target frame height",
    )

    # =========================================================================
    # PDD Extraction Configuration
    # =========================================================================
    max_process_depth: int = Field(
        default=5,
        description="Maximum process hierarchy depth",
    )
    include_subprocesses: bool = Field(
        default=True,
        description="Include subprocess documentation",
    )
    include_decisions: bool = Field(
        default=True,
        description="Include decision points",
    )

    # =========================================================================
    # Output Configuration
    # =========================================================================
    output_format: str = Field(
        default="docx",
        description="Output document format",
    )
    include_screenshots: bool = Field(
        default=True,
        description="Include screenshots in output",
    )
    include_flowcharts: bool = Field(
        default=True,
        description="Include flowcharts in output",
    )
    include_transcript: bool = Field(
        default=False,
        description="Include full transcript in output",
    )
    validation_enabled: bool = Field(
        default=True,
        description="Enable output validation",
    )

    # =========================================================================
    # Logging Configuration
    # =========================================================================
    log_level: str = Field(
        default="INFO",
        description="Logging level",
    )
    log_file: Optional[str] = Field(
        default="logs/meeting-to-pdd.log",
        description="Log file path",
    )
    log_to_console: bool = Field(
        default=True,
        description="Enable console logging",
    )
    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format string",
    )

    # =========================================================================
    # Path Configuration
    # =========================================================================
    data_dir: Path = Field(
        default=Path("data"),
        description="Base data directory",
    )
    input_dir: Path = Field(
        default=Path("data/input"),
        description="Input video directory",
    )
    output_dir: Path = Field(
        default=Path("data/output"),
        description="Output PDD directory",
    )
    intermediate_dir: Path = Field(
        default=Path("data/intermediate"),
        description="Intermediate files directory",
    )
    models_dir: Path = Field(
        default=Path("data/models"),
        description="Cached models directory",
    )
    templates_dir: Path = Field(
        default=Path("templates"),
        description="Document templates directory",
    )
    resources_dir: Path = Field(
        default=Path("resources"),
        description="Resource files directory",
    )

    @field_validator("data_dir", "input_dir", "output_dir", "intermediate_dir", "models_dir", "templates_dir", "resources_dir", mode="before")
    @classmethod
    def convert_to_path(cls, v):
        """Convert string paths to Path objects."""
        if isinstance(v, str):
            return Path(v)
        return v

    def ensure_directories(self) -> None:
        """Create all necessary directories if they don't exist."""
        directories = [
            self.input_dir,
            self.output_dir,
            self.intermediate_dir,
            self.models_dir,
            self.templates_dir,
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

        if self.log_file:
            log_path = Path(self.log_file).parent
            log_path.mkdir(parents=True, exist_ok=True)

    @property
    def is_groq_configured(self) -> bool:
        """Check if Groq is properly configured."""
        return bool(self.groq_api_key)

    @property
    def is_gemini_configured(self) -> bool:
        """Check if Gemini is properly configured."""
        return bool(self.google_api_key)

    @property
    def is_diarization_configured(self) -> bool:
        """Check if speaker diarization is properly configured."""
        return bool(self.pyannote_auth_token)

    @property
    def is_ollama_configured(self) -> bool:
        """Check if Ollama is properly configured."""
        return bool(self.ollama_host)

    @property
    def is_any_llm_configured(self) -> bool:
        """Check if any LLM provider is configured."""
        return self.is_groq_configured or self.is_gemini_configured or self.is_ollama_configured


# Global configuration instance
config = Config()