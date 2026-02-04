# src/core/exceptions.py
"""
Custom exception hierarchy for Meeting to PDD Agent.

Provides specific exceptions for different failure modes with contextual information.
"""

from typing import Any, Dict, Optional


class MeetingToPDDError(Exception):
    """Base exception for all Meeting to PDD Agent errors."""

    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or "UNKNOWN_ERROR"
        self.context = context or {}

    def __str__(self) -> str:
        if self.context:
            return f"[{self.error_code}] {self.message} | Context: {self.context}"
        return f"[{self.error_code}] {self.message}"


# =============================================================================
# Audio Processing Exceptions
# =============================================================================


class AudioExtractionError(MeetingToPDDError):
    """Raised when audio extraction from video fails."""

    def __init__(
        self,
        message: str = "Audio extraction failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="AUDIO_EXTRACTION_ERROR",
            context=context,
        )


class AudioPreprocessingError(MeetingToPDDError):
    """Raised when audio preprocessing fails."""

    def __init__(
        self,
        message: str = "Audio preprocessing failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="AUDIO_PREPROCESSING_ERROR",
            context=context,
        )


# =============================================================================
# Transcription Exceptions
# =============================================================================


class TranscriptionError(MeetingToPDDError):
    """Raised when transcription fails."""

    def __init__(
        self,
        message: str = "Transcription failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="TRANSCRIPTION_ERROR",
            context=context,
        )


class DiarizationError(MeetingToPDDError):
    """Raised when speaker diarization fails."""

    def __init__(
        self,
        message: str = "Speaker diarization failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="DIARIZATION_ERROR",
            context=context,
        )


class AlignmentError(MeetingToPDDError):
    """Raised when word-level alignment fails."""

    def __init__(
        self,
        message: str = "Word alignment failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="ALIGNMENT_ERROR",
            context=context,
        )


# =============================================================================
# LLM Exceptions
# =============================================================================


class LLMError(MeetingToPDDError):
    """Raised when LLM operations fail."""

    def __init__(
        self,
        message: str = "LLM operation failed",
        provider: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None,
        error_code: Optional[str] = None,
    ):
        ctx = context or {}
        if provider:
            ctx["provider"] = provider
        super().__init__(
            message=message,
            error_code=error_code or "LLM_ERROR",
            context=ctx,
        )

class LLMFallbackExhaustedError(LLMError):
    """Raised when all LLM providers in fallback chain fail."""

    def __init__(
        self,
        message: str = "All LLM providers failed",
        attempted_providers: Optional[list] = None,
        context: Optional[Dict[str, Any]] = None,
    ):
        ctx = context or {}
        if attempted_providers:
            ctx["attempted_providers"] = attempted_providers
        super().__init__(
            message=message,
            error_code="LLM_FALLBACK_EXHAUSTED",
            context=ctx,
        )


class LLMRateLimitError(LLMError):
    """Raised when LLM rate limit is hit."""

    def __init__(
        self,
        message: str = "LLM rate limit exceeded",
        provider: Optional[str] = None,
        retry_after: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
    ):
        ctx = context or {}
        if retry_after:
            ctx["retry_after"] = retry_after
        super().__init__(
            message=message,
            provider=provider,
            context=ctx,
        )


# =============================================================================
# Content Processing Exceptions
# =============================================================================


class ClassificationError(MeetingToPDDError):
    """Raised when content classification fails."""

    def __init__(
        self,
        message: str = "Content classification failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="CLASSIFICATION_ERROR",
            context=context,
        )


class ExtractionError(MeetingToPDDError):
    """Raised when PDD data extraction fails."""

    def __init__(
        self,
        message: str = "PDD data extraction failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="EXTRACTION_ERROR",
            context=context,
        )


class EntityExtractionError(MeetingToPDDError):
    """Raised when entity extraction fails."""

    def __init__(
        self,
        message: str = "Entity extraction failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="ENTITY_EXTRACTION_ERROR",
            context=context,
        )


# =============================================================================
# Flowchart Exceptions
# =============================================================================


class FlowchartError(MeetingToPDDError):
    """Raised when flowchart generation fails."""

    def __init__(
        self,
        message: str = "Flowchart generation failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="FLOWCHART_ERROR",
            context=context,
        )


class FlowchartRenderError(FlowchartError):
    """Raised when flowchart rendering fails."""

    def __init__(
        self,
        message: str = "Flowchart rendering failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            context=context,
        )
        self.error_code = "FLOWCHART_RENDER_ERROR"


# =============================================================================
# Frame Processing Exceptions
# =============================================================================


class FrameExtractionError(MeetingToPDDError):
    """Raised when frame extraction fails."""

    def __init__(
        self,
        message: str = "Frame extraction failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="FRAME_EXTRACTION_ERROR",
            context=context,
        )


class FrameQualityError(MeetingToPDDError):
    """Raised when frame quality check fails."""

    def __init__(
        self,
        message: str = "Frame quality check failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="FRAME_QUALITY_ERROR",
            context=context,
        )


# =============================================================================
# Document Assembly Exceptions
# =============================================================================


class DocumentAssemblyError(MeetingToPDDError):
    """Raised when document assembly fails."""

    def __init__(
        self,
        message: str = "Document assembly failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="DOCUMENT_ASSEMBLY_ERROR",
            context=context,
        )


class TemplateError(MeetingToPDDError):
    """Raised when template processing fails."""

    def __init__(
        self,
        message: str = "Template processing failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="TEMPLATE_ERROR",
            context=context,
        )


class ImageHandlerError(MeetingToPDDError):
    """Raised when image handling fails."""

    def __init__(
        self,
        message: str = "Image handling failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="IMAGE_HANDLER_ERROR",
            context=context,
        )


# =============================================================================
# Validation Exceptions
# =============================================================================


class ValidationError(MeetingToPDDError):
    """Raised when validation fails."""

    def __init__(
        self,
        message: str = "Validation failed",
        validation_errors: Optional[list] = None,
        context: Optional[Dict[str, Any]] = None,
    ):
        ctx = context or {}
        if validation_errors:
            ctx["validation_errors"] = validation_errors
        super().__init__(
            message=message,
            error_code="VALIDATION_ERROR",
            context=ctx,
        )


class QualityScoreError(MeetingToPDDError):
    """Raised when quality scoring fails."""

    def __init__(
        self,
        message: str = "Quality scoring failed",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="QUALITY_SCORE_ERROR",
            context=context,
        )


# =============================================================================
# Configuration Exceptions
# =============================================================================


class ConfigurationError(MeetingToPDDError):
    """Raised when configuration is invalid."""

    def __init__(
        self,
        message: str = "Invalid configuration",
        context: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(
            message=message,
            error_code="CONFIGURATION_ERROR",
            context=context,
        )
