# src/extraction/schemas.py
"""
Pydantic schemas for PDD structure.

Defines the complete data model for Process Definition Documents.
"""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class StepType(str, Enum):
    """Types of process steps."""

    ACTION = "action"
    DECISION = "decision"
    INPUT = "input"
    OUTPUT = "output"
    WAIT = "wait"
    SUBPROCESS = "subprocess"


class IOType(str, Enum):
    """Types of inputs/outputs."""

    DATA = "data"
    DOCUMENT = "document"
    EMAIL = "email"
    FILE = "file"
    API = "api"
    SCREEN = "screen"
    INPUT = "input"
    OUTPUT = "output"


class ExceptionSeverity(str, Enum):
    """Severity levels for exceptions."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class BaseSchema(BaseModel):
    """Base schema with common methods."""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return self.model_dump()


class Application(BaseSchema):
    """An application or system used in the process."""

    name: str = Field(description="Application name")
    description: Optional[str] = Field(None, description="Application description")
    version: Optional[str] = Field(None, description="Application version")
    type: Optional[str] = Field(None, description="Application type (web, desktop, etc.)")
    url: Optional[str] = Field(None, description="Application URL if applicable")
    access_details: Optional[str] = Field(None, description="How to access the application")
    screenshots: List[str] = Field(default_factory=list, description="Screenshot references")


class InputOutput(BaseSchema):
    """An input or output in the process."""

    name: str = Field(description="Input/output name")
    description: Optional[str] = Field(None, description="Description")
    io_type: IOType = Field(default=IOType.DATA, description="Type of I/O")
    source: Optional[str] = Field(None, description="Source application/system")
    destination: Optional[str] = Field(None, description="Destination application/system")
    format: Optional[str] = Field(None, description="Data format")
    example: Optional[str] = Field(None, description="Example value")
    required: bool = Field(default=True, description="Whether this is required")


class DecisionPoint(BaseSchema):
    """A decision point in the process."""

    id: str = Field(description="Decision identifier")
    description: str = Field(description="Decision description")
    condition: str = Field(description="Decision condition/rule")
    true_branch: str = Field(description="Path if condition is true")
    false_branch: str = Field(description="Path if condition is false")
    notes: Optional[str] = Field(None, description="Additional notes")


class ExceptionHandling(BaseSchema):
    """Exception handling for a process step."""

    id: str = Field(description="Exception identifier")
    description: str = Field(description="Exception description")
    trigger: str = Field(description="What triggers this exception")
    severity: ExceptionSeverity = Field(default=ExceptionSeverity.MEDIUM)
    handling_steps: List[str] = Field(default_factory=list, description="Steps to handle")
    escalation: Optional[str] = Field(None, description="Escalation procedure")
    retry_logic: Optional[str] = Field(None, description="Retry logic if applicable")


class BusinessRule(BaseSchema):
    """A business rule governing the process."""

    id: str = Field(description="Rule identifier")
    description: str = Field(description="Rule description")
    condition: Optional[str] = Field(None, description="When this rule applies")
    action: Optional[str] = Field(None, description="What the rule enforces")
    source: Optional[str] = Field(None, description="Source of the rule")
    notes: Optional[str] = Field(None, description="Additional notes")


class ProcessStep(BaseSchema):
    """A single step in the process."""

    step_number: int = Field(description="Step sequence number")
    title: str = Field(description="Step title")
    description: str = Field(description="Step description")
    step_type: StepType = Field(default=StepType.ACTION)

    # Actors and systems
    actor: Optional[str] = Field(None, description="Who performs this step")
    application: Optional[str] = Field(None, description="Application used")

    # Details
    instructions: List[str] = Field(default_factory=list, description="Detailed instructions")
    expected_result: Optional[str] = Field(None, description="Expected outcome")

    # Timing
    estimated_time: Optional[str] = Field(None, description="Estimated time")
    wait_time: Optional[str] = Field(None, description="Wait time if applicable")

    # References
    inputs: List[str] = Field(default_factory=list, description="Input references")
    outputs: List[str] = Field(default_factory=list, description="Output references")
    decisions: List[str] = Field(default_factory=list, description="Decision point references")
    exceptions: List[str] = Field(default_factory=list, description="Exception references")

    # Media
    screenshots: List[str] = Field(default_factory=list, description="Screenshot references")

    # Source
    transcript_ref: Optional[str] = Field(None, description="Source transcript reference")
    timestamp: Optional[float] = Field(None, description="Source timestamp")


class ProcessFlow(BaseSchema):
    """The overall process flow."""

    name: str = Field(description="Process name")
    description: Optional[str] = Field(None, description="Process description")
    version: Optional[str] = Field(None, description="Process version")
    owner: Optional[str] = Field(None, description="Process owner")

    # Steps
    steps: List[ProcessStep] = Field(default_factory=list)

    # Flow elements
    decisions: List[DecisionPoint] = Field(default_factory=list)
    exceptions: List[ExceptionHandling] = Field(default_factory=list)

    # Diagram
    flowchart: Optional[str] = Field(None, description="Flowchart reference")


class PDDMetadata(BaseSchema):
    """Metadata for the PDD document."""

    title: str = Field(description="Document title")
    version: str = Field(default="1.0", description="Document version")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None
    author: Optional[str] = Field(None, description="Document author")

    # Source
    source_meeting: Optional[str] = Field(None, description="Source meeting recording")
    meeting_date: Optional[datetime] = None
    participants: List[str] = Field(default_factory=list)

    # Status
    status: str = Field(default="draft", description="Document status")
    review_status: Optional[str] = None

    # Custom
    tags: List[str] = Field(default_factory=list)
    custom_fields: Dict[str, Any] = Field(default_factory=dict)


class PDDDocument(BaseSchema):
    """Complete Process Definition Document."""

    # Metadata
    metadata: PDDMetadata

    # Overview
    executive_summary: Optional[str] = Field(None, description="Executive summary")
    process_overview: Optional[str] = Field(None, description="Process overview")
    scope: Optional[str] = Field(None, description="Process scope")

    # Process details
    process: ProcessFlow

    # Catalogs
    applications: List[Application] = Field(default_factory=list)
    inputs: List[InputOutput] = Field(default_factory=list)
    outputs: List[InputOutput] = Field(default_factory=list)
    business_rules: List[BusinessRule] = Field(default_factory=list)

    # Additional
    assumptions: List[str] = Field(default_factory=list)
    constraints: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)

    # Media
    screenshots: List[str] = Field(default_factory=list)
    diagrams: List[str] = Field(default_factory=list)

    # Optional transcript
    transcript: Optional[str] = None

    def to_json(self, indent: int = 2) -> str:
        """Convert to JSON string."""
        return self.model_dump_json(indent=indent)

    def get_step_by_number(self, step_number: int) -> Optional[ProcessStep]:
        """Get a step by its number."""
        for step in self.process.steps:
            if step.step_number == step_number:
                return step
        return None

    def get_application_by_name(self, name: str) -> Optional[Application]:
        """Get an application by name."""
        for app in self.applications:
            if app.name.lower() == name.lower():
                return app
        return None

    def get_decision_by_id(self, decision_id: str) -> Optional[DecisionPoint]:
        """Get a decision point by ID."""
        for decision in self.process.decisions:
            if decision.id == decision_id:
                return decision
        return None

    def get_exception_by_id(self, exception_id: str) -> Optional[ExceptionHandling]:
        """Get an exception by ID."""
        for exc in self.process.exceptions:
            if exc.id == exception_id:
                return exc
        return None

    def add_step(self, step: ProcessStep) -> None:
        """Add a process step."""
        self.process.steps.append(step)
        # Re-sort by step number
        self.process.steps.sort(key=lambda s: s.step_number)

    def add_application(self, app: Application) -> None:
        """Add an application if not already present."""
        if not self.get_application_by_name(app.name):
            self.applications.append(app)

    def add_input(self, io: InputOutput) -> None:
        """Add an input."""
        self.inputs.append(io)

    def add_output(self, io: InputOutput) -> None:
        """Add an output."""
        self.outputs.append(io)

    def add_business_rule(self, rule: BusinessRule) -> None:
        """Add a business rule."""
        self.business_rules.append(rule)