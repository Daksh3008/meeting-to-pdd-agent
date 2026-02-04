# main.py
"""
Meeting to PDD Agent - Main orchestration module.

Coordinates all components to convert meeting recordings into
enterprise-grade Process Definition Documents.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

from config import config
from src.assembly.document_builder import DocumentBuilder
from src.audio.extractor import AudioExtractor
from src.audio.preprocessor import AudioPreprocessor
from src.classification.classifier import ContentClassifier
from src.core.llm_manager import LLMManager
from src.core.logger import get_logger, setup_logging
from src.extraction.pdd_extractor import PDDExtractor
from src.flowchart.graphviz_renderer import GraphvizFlowchartRenderer
from src.frames.frame_extractor import FrameExtractor
from src.transcription.diarizer import SpeakerDiarizer
from src.transcription.transcriber import WhisperTranscriber
from src.validation.report_generator import ValidationReportGenerator
from src.validation.validator import PDDValidator

logger = get_logger(__name__)


class MeetingToPDDAgent:
    """Main agent orchestrating the PDD generation pipeline."""

    def __init__(self):
        """Initialize the agent with all components."""
        # Ensure directories exist
        config.ensure_directories()

        # Check LLM configuration
        if not config.is_any_llm_configured:
            raise RuntimeError(
                "No LLM provider configured. Please set GROQ_API_KEY or GOOGLE_API_KEY in .env file."
            )

        # Initialize LLM Manager with Ollama (primary), Groq (secondary), and Gemini (tertiary)
        self.llm_manager = LLMManager(
            groq_api_key=config.groq_api_key if config.is_groq_configured else None,
            groq_model=config.groq_model,
            google_api_key=config.google_api_key if config.is_gemini_configured else None,
            gemini_model=config.gemini_model,
            ollama_host=config.ollama_host if config.is_ollama_configured else None,
            ollama_port=config.ollama_port,
            ollama_model=config.ollama_model,
            fallback_chain=config.fallback_chain,
            timeout=config.llm_timeout,
        )

        # Initialize components
        self.audio_extractor = AudioExtractor(
            sample_rate=config.audio_sample_rate,
            channels=config.audio_channels,
        )
        self.audio_preprocessor = AudioPreprocessor(
            noise_reduction_strength=config.noise_reduction_strength,
            normalize=config.normalize_audio,
        )
        self.transcriber = WhisperTranscriber(
            model_size=config.whisper_model,
            device=config.whisper_device,
            compute_type=config.whisper_compute_type,
            language=config.whisper_language,
        )
        self.diarizer = SpeakerDiarizer(
            auth_token=config.pyannote_auth_token,
            model=config.pyannote_model,
            min_speakers=config.min_speakers,
            max_speakers=config.max_speakers,
        ) if config.is_diarization_configured else None
        # Use smaller batch size for Ollama to prevent timeouts
        batch_size = 1 if self.llm_manager.get_active_provider() == "ollama" else 5
        self.classifier = ContentClassifier(self.llm_manager, batch_size=batch_size)
        self.pdd_extractor = PDDExtractor(self.llm_manager)
        self.frame_extractor = FrameExtractor(
            target_width=config.frame_width,
            target_height=config.frame_height,
        )
        self.flowchart_renderer = GraphvizFlowchartRenderer(
            output_dir=config.output_dir
        )
        self.document_builder = DocumentBuilder()
        self.validator = PDDValidator()
        self.report_generator = ValidationReportGenerator(validator=self.validator)

        logger.info("Meeting to PDD Agent initialized")
        logger.info(f"Active LLM provider: {self.llm_manager.get_active_provider()}")

    def process(
        self,
        video_path: Path,
        output_path: Optional[Path] = None,
        metadata: Optional[dict] = None,
    ) -> Path:
        """
        Process a meeting video and generate PDD.

        Args:
            video_path: Path to video file
            output_path: Optional output path
            metadata: Optional document metadata

        Returns:
            Path to generated PDD
        """
        video_path = Path(video_path)

        if not video_path.exists():
            raise FileNotFoundError(f"Video file not found: {video_path}")

        # Set default output path
        if output_path is None:
            output_path = config.output_dir / f"{video_path.stem}_PDD.docx"

        logger.info(f"Processing meeting: {video_path.name}")

        # Step 1: Extract audio
        logger.info("Step 1/8: Extracting audio...")
        audio_path = self.audio_extractor.extract(video_path)

        # Step 2: Preprocess audio
        logger.info("Step 2/8: Preprocessing audio...")
        try:
            processed_audio = self.audio_preprocessor.process(audio_path)
        except Exception as e:
            logger.warning(f"Audio preprocessing failed, using raw audio: {e}")
            processed_audio = audio_path

        # Step 3: Transcribe
        logger.info("Step 3/8: Transcribing audio...")
        transcription = self.transcriber.transcribe(processed_audio)

        # Step 4: Speaker diarization (if configured)
        if self.diarizer:
            logger.info("Step 4/8: Performing speaker diarization...")
            try:
                diarization = self.diarizer.diarize(processed_audio)

                # Merge transcription with diarization
                from src.transcription.aligner import merge_transcription_diarization
                merged_segments = merge_transcription_diarization(
                    transcription.to_dict(),
                    diarization.to_dict(),
                )
            except Exception as e:
                logger.warning(f"Diarization failed, proceeding without speaker labels: {e}")
                merged_segments = [
                    {
                        "text": seg.text,
                        "start": seg.start,
                        "end": seg.end,
                        "speaker": "UNKNOWN",
                    }
                    for seg in transcription.segments
                ]
        else:
            logger.info("Step 4/8: Skipping speaker diarization (not configured)")
            merged_segments = [
                {
                    "text": seg.text,
                    "start": seg.start,
                    "end": seg.end,
                    "speaker": seg.speaker or "UNKNOWN",
                }
                for seg in transcription.segments
            ]

        # Step 5: Classify content
        logger.info("Step 5/8: Classifying content...")
        classified = self.classifier.classify_batch(merged_segments)

        # Step 6: Extract PDD data
        logger.info("Step 6/8: Extracting PDD structure...")
        doc_metadata = metadata or {
            "title": f"Process Definition - {video_path.stem}",
            "source_meeting": str(video_path),
        }
        pdd = self.pdd_extractor.extract(
            [c.to_dict() for c in classified],
            metadata=doc_metadata,
        )

        # Step 7: Extract frames and generate flowcharts
        frame_paths = {}
        if config.include_screenshots:
            logger.info("Step 7/8: Extracting screenshots...")
            frames_dir = config.intermediate_dir / f"{video_path.stem}_frames"
            frames_dir.mkdir(exist_ok=True)

            # Extract frames for steps
            step_timestamps = [
                {"step_number": step.step_number, "timestamp": step.timestamp}
                for step in pdd.process.steps
                if step.timestamp
            ]

            if step_timestamps:
                extracted_frames = self.frame_extractor.extract_for_steps(
                    video_path=video_path,
                    steps=step_timestamps,
                    output_dir=frames_dir,
                )
                frame_paths = extracted_frames
                logger.info(f"Extracted {len(frame_paths)} frames for {len(step_timestamps)} steps")
        else:
            logger.info("Step 7/8: Skipping screenshot extraction")

        # Generate flowchart
        flowchart_path = None
        if config.include_flowcharts:
            logger.info("Generating process flowchart...")
            try:
                flowchart_path = self.flowchart_renderer.render(
                    document=pdd,
                    output_path=config.output_dir / f"{video_path.stem}_flowchart.png",
                    format="png",
                    detailed=True
                )
                logger.info(f"Flowchart generated: {flowchart_path}")
            except Exception as e:
                logger.warning(f"Flowchart generation failed: {e}")

        # Step 8: Build document
        logger.info("Step 8/8: Building Word document...")
        output_path = self.document_builder.build(
            document=pdd,
            output_path=output_path,
            frame_paths=frame_paths,
            flowchart_path=flowchart_path,
        )

        # Validate if enabled
        if config.validation_enabled:
            logger.info("Validating generated PDD...")
            report_path = output_path.with_suffix(".validation.json")
            self.report_generator.generate(pdd, report_path)

        logger.info(f"PDD generation complete: {output_path}")
        return output_path

    def process_batch(
        self,
        video_paths: list,
        output_dir: Optional[Path] = None,
    ) -> list:
        """
        Process multiple videos.

        Args:
            video_paths: List of video paths
            output_dir: Output directory

        Returns:
            List of output paths
        """
        output_dir = output_dir or config.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)

        results = []
        for video_path in video_paths:
            try:
                output_path = output_dir / f"{Path(video_path).stem}_PDD.docx"
                result = self.process(video_path, output_path)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {video_path}: {e}")
                results.append(None)

        return results


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Convert meeting recordings to Process Definition Documents"
    )
    parser.add_argument(
        "input",
        help="Input video file or directory",
    )
    parser.add_argument(
        "-o", "--output",
        help="Output file or directory",
    )
    parser.add_argument(
        "--title",
        help="PDD title",
    )
    parser.add_argument(
        "--author",
        help="PDD author",
    )
    parser.add_argument(
        "--version",
        default="1.0",
        help="PDD version",
    )
    parser.add_argument(
        "--no-validation",
        action="store_true",
        help="Skip validation",
    )
    parser.add_argument(
        "--no-screenshots",
        action="store_true",
        help="Skip screenshot extraction",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Verbose output",
    )

    args = parser.parse_args()

    # Setup logging
    log_level = "DEBUG" if args.verbose else config.log_level
    setup_logging(level=log_level, log_file=config.log_file)

    # Override config
    if args.no_validation:
        config.validation_enabled = False
    if args.no_screenshots:
        config.include_screenshots = False

    # Prepare metadata
    metadata = {
        "title": args.title or "Process Definition Document",
        "author": args.author,
        "version": args.version,
    }

    # Initialize agent
    try:
        agent = MeetingToPDDAgent()
    except Exception as e:
        print(f"Error initializing agent: {e}")
        sys.exit(1)

    # Process input
    input_path = Path(args.input)

    if input_path.is_file():
        # Single file
        output_path = Path(args.output) if args.output else None
        try:
            result = agent.process(input_path, output_path, metadata)
            print(f"\n✓ PDD generated: {result}")
        except Exception as e:
            print(f"\n✗ Error processing video: {e}")
            sys.exit(1)

    elif input_path.is_dir():
        # Batch processing
        video_extensions = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
        videos = [
            f for f in input_path.iterdir()
            if f.suffix.lower() in video_extensions
        ]

        if not videos:
            print(f"No video files found in {input_path}")
            sys.exit(1)

        output_dir = Path(args.output) if args.output else config.output_dir
        results = agent.process_batch(videos, output_dir)

        print(f"\nProcessed {len(results)} videos:")
        for video, result in zip(videos, results):
            status = "✓" if result else "✗"
            print(f"  {status} {video.name}")
    else:
        print(f"Input not found: {input_path}")
        sys.exit(1)


if __name__ == "__main__":
    main()