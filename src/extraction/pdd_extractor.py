# src/extraction/pdd_extractor.py
"""
Structured PDD extraction from classified transcripts.

Extracts process steps, decisions, exceptions, and other PDD elements
from classified transcript segments using LLM.
"""

from typing import Any, Dict, List, Optional

from ..core.llm_manager import LLMManager
from ..core.logger import get_logger
from .schemas import (
    Application,
    BusinessRule,
    DecisionPoint,
    ExceptionHandling,
    InputOutput,
    IOType,
    PDDDocument,
    PDDMetadata,
    ProcessFlow,
    ProcessStep,
    StepType,
)

logger = get_logger(__name__)


class PDDExtractor:
    """Extract structured PDD data from transcripts."""

    def __init__(self, llm_manager: LLMManager):
        """
        Initialize PDD extractor.

        Args:
            llm_manager: LLM manager for extraction
        """
        self.llm_manager = llm_manager

    def extract(
        self,
        classified_segments: List[Dict[str, Any]],
        metadata: Optional[Dict[str, Any]] = None,
    ) -> PDDDocument:
        """
        Extract complete PDD from classified segments.

        Args:
            classified_segments: Classified transcript segments
            metadata: Optional document metadata

        Returns:
            PDDDocument with extracted data
        """
        logger.info(f"Extracting PDD from {len(classified_segments)} segments")

        # Create base document
        doc = self._create_base_document(metadata)

        # Extract process steps
        steps = self._extract_steps(classified_segments)
        for step in steps:
            doc.add_step(step)

        # Extract applications
        applications = self._extract_applications(classified_segments)
        for app in applications:
            doc.add_application(app)

        # extract inputs/outputs
        ios = self._extract_inputs_outputs(classified_segments)
        for io in ios:
            if io.io_type in [IOType.INPUT, IOType.DATA]:
                doc.add_input(io)
            else:
                doc.add_output(io)

        # Extract decisions
        decisions = self._extract_decisions(classified_segments)
        for decision in decisions:
            doc.process.decisions.append(decision)

        # Extract exceptions
        exceptions = self._extract_exceptions(classified_segments)
        for exc in exceptions:
            doc.process.exceptions.append(exc)

        # Extract business rules
        rules = self._extract_business_rules(classified_segments)
        for rule in rules:
            doc.add_business_rule(rule)

        # Generate overview
        doc.process_overview = self._generate_overview(doc)

        logger.info(f"PDD extraction complete: {len(doc.process.steps)} steps")
        return doc

    def _create_base_document(
        self,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> PDDDocument:
        """Create base PDD document with metadata."""
        meta = metadata or {}
        
        pdd_metadata = PDDMetadata(
            title=meta.get("title", "Process Definition Document"),
            version=meta.get("version", "1.0"),
            author=meta.get("author"),
            source_meeting=meta.get("source_meeting"),
            meeting_date=meta.get("meeting_date"),
            participants=meta.get("participants", []),
        )

        process_flow = ProcessFlow(
            name=meta.get("process_name", "Untitled Process"),
            description=meta.get("process_description"),
        )

        return PDDDocument(
            metadata=pdd_metadata,
            process=process_flow,
        )

    def _extract_steps(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[ProcessStep]:
        """Extract process steps from segments."""
        steps = []
        step_number = 1

        # Filter to process-related segments
        process_segments = [
            seg for seg in segments
            if seg.get("content_type") in [
                "process_step", "action", "decision"
            ]
        ]

        for seg in process_segments:
            try:
                step = self._parse_step(seg, step_number)
                if step:
                    steps.append(step)
                    step_number += 1
            except Exception as e:
                logger.warning(f"Failed to parse step: {e}")

        return steps

    def _parse_step(
        self,
        segment: Dict[str, Any],
        step_number: int,
    ) -> Optional[ProcessStep]:
        """Parse a single step from a segment."""
        text = segment.get("text", "")
        if not text:
            return None

        prompt = f"""Parse the following process step description into structured data.

Transcript: "{text}"

Respond with a JSON object in this exact format:
{{
    "title": "<brief step title>",
    "description": "<step description>",
    "actor": "<who performs this step>",
    "application": "<application/system used>",
    "instructions": ["<instruction 1>", "<instruction 2>"],
    "expected_result": "<expected outcome>",
    "estimated_time": "<time estimate if mentioned>"
}}

If information is not available, use null or empty arrays."""

        try:
            response = self.llm_manager.generate_json(
                prompt=prompt,
                temperature=0.2,
            )

            return ProcessStep(
                step_number=step_number,
                title=response.get("title", f"Step {step_number}"),
                description=response.get("description", text),
                actor=response.get("actor"),
                application=response.get("application"),
                instructions=response.get("instructions", []),
                expected_result=response.get("expected_result"),
                estimated_time=response.get("estimated_time"),
                transcript_ref=text[:100],
                timestamp=segment.get("start"),
            )

        except Exception as e:
            logger.warning(f"Step parsing failed: {e}")
            # Return basic step
            return ProcessStep(
                step_number=step_number,
                title=f"Step {step_number}",
                description=text,
                timestamp=segment.get("start"),
            )

    def _extract_applications(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[Application]:
        """Extract applications mentioned in segments."""
        # Collect all text
        all_text = " ".join(seg.get("text", "") for seg in segments)

        prompt = f"""Extract all applications, systems, and tools mentioned in the following text.

Text: "{all_text[:2000]}"

Respond with a JSON array in this exact format:
[
    {{
        "name": "<application name>",
        "description": "<brief description>",
        "type": "<web|desktop|mobile|api|database>"
    }}
]

Include only real applications mentioned in the text."""

        try:
            response = self.llm_manager.generate_json(
                prompt=prompt,
                temperature=0.2,
            )

            apps = []
            for app_data in response if isinstance(response, list) else []:
                apps.append(Application(
                    name=app_data.get("name", "Unknown"),
                    description=app_data.get("description"),
                    type=app_data.get("type"),
                ))
            return apps

        except Exception as e:
            logger.warning(f"Application extraction failed: {e}")
            return []

    def _extract_inputs_outputs(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[InputOutput]:
        """Extract inputs and outputs from segments."""
        all_text = " ".join(seg.get("text", "") for seg in segments)

        prompt = f"""Extract all inputs and outputs mentioned in the following text.

Text: "{all_text[:2000]}"

Respond with a JSON array in this exact format:
[
    {{
        "name": "<input/output name>",
        "description": "<brief description>",
        "io_type": "<data|document|email|file|api|screen>",
        "source": "<where it comes from>",
        "destination": "<where it goes>",
        "required": true/false
    }}
]

Include only real inputs/outputs mentioned in the text."""

        try:
            response = self.llm_manager.generate_json(
                prompt=prompt,
                temperature=0.2,
            )

            ios = []
            for io_data in response if isinstance(response, list) else []:
                ios.append(InputOutput(
                    name=io_data.get("name", "Unknown"),
                    description=io_data.get("description"),
                    io_type=IOType(io_data.get("io_type", "data")),
                    source=io_data.get("source"),
                    destination=io_data.get("destination"),
                    required=io_data.get("required", True),
                ))
            return ios

        except Exception as e:
            logger.warning(f"I/O extraction failed: {e}")
            return []

    def _extract_decisions(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[DecisionPoint]:
        """Extract decision points from segments."""
        decision_segments = [
            seg for seg in segments
            if seg.get("content_type") == "decision"
        ]

        decisions = []
        for i, seg in enumerate(decision_segments):
            text = seg.get("text", "")
            if not text:
                continue

            prompt = f"""Parse the following decision point into structured data.

Decision: "{text}"

Respond with a JSON object in this exact format:
{{
    "description": "<decision description>",
    "condition": "<the condition being checked>",
    "true_branch": "<what happens if true>",
    "false_branch": "<what happens if false>"
}}

If information is not available, use null."""

            try:
                response = self.llm_manager.generate_json(
                    prompt=prompt,
                    temperature=0.2,
                )

                decisions.append(DecisionPoint(
                    id=f"D{i+1:03d}",
                    description=response.get("description", text),
                    condition=response.get("condition", "Unknown"),
                    true_branch=response.get("true_branch", "Continue"),
                    false_branch=response.get("false_branch", "Stop"),
                ))

            except Exception as e:
                logger.warning(f"Decision parsing failed: {e}")

        return decisions

    def _extract_exceptions(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[ExceptionHandling]:
        """Extract exception handling from segments."""
        exception_segments = [
            seg for seg in segments
            if seg.get("content_type") == "exception"
        ]

        exceptions = []
        for i, seg in enumerate(exception_segments):
            text = seg.get("text", "")
            if not text:
                continue

            prompt = f"""Parse the following exception scenario into structured data.

Exception: "{text}"

Respond with a JSON object in this exact format:
{{
    "description": "<exception description>",
    "trigger": "<what triggers this exception>",
    "severity": "<low|medium|high|critical>",
    "handling_steps": ["<step 1>", "<step 2>"],
    "escalation": "<escalation procedure if any>"
}}

If information is not available, use null or empty arrays."""

            try:
                response = self.llm_manager.generate_json(
                    prompt=prompt,
                    temperature=0.2,
                )

                from .schemas import ExceptionSeverity
                severity_str = response.get("severity", "medium").lower()
                
                exceptions.append(ExceptionHandling(
                    id=f"E{i+1:03d}",
                    description=response.get("description", text),
                    trigger=response.get("trigger", "Unknown"),
                    severity=ExceptionSeverity(severity_str),
                    handling_steps=response.get("handling_steps", []),
                    escalation=response.get("escalation"),
                ))

            except Exception as e:
                logger.warning(f"Exception parsing failed: {e}")

        return exceptions

    def _extract_business_rules(
        self,
        segments: List[Dict[str, Any]],
    ) -> List[BusinessRule]:
        """Extract business rules from segments."""
        rule_segments = [
            seg for seg in segments
            if seg.get("content_type") == "business_rule"
        ]

        rules = []
        for i, seg in enumerate(rule_segments):
            text = seg.get("text", "")
            if not text:
                continue

            prompt = f"""Parse the following business rule into structured data.

Rule: "{text}"

Respond with a JSON object in this exact format:
{{
    "description": "<rule description>",
    "condition": "<when this rule applies>",
    "action": "<what the rule enforces>"
}}

If information is not available, use null."""

            try:
                response = self.llm_manager.generate_json(
                    prompt=prompt,
                    temperature=0.2,
                )

                rules.append(BusinessRule(
                    id=f"R{i+1:03d}",
                    description=response.get("description", text),
                    condition=response.get("condition"),
                    action=response.get("action"),
                ))

            except Exception as e:
                logger.warning(f"Rule parsing failed: {e}")

        return rules

    def _generate_overview(self, doc: PDDDocument) -> str:
        """Generate process overview from document."""
        steps_summary = f"""This process consists of {len(doc.process.steps)} steps:

"""
        for step in doc.process.steps[:5]:  # First 5 steps
            steps_summary += f"{step.step_number}. {step.title}\n"
        
        if len(doc.process.steps) > 5:
            steps_summary += f"... and {len(doc.process.steps) - 5} more steps\n"

        apps_summary = ""
        if doc.applications:
            apps_summary = f"\nApplications used: {', '.join(a.name for a in doc.applications)}\n"

        return steps_summary + apps_summary
