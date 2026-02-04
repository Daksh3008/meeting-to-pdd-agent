# src/cataloging/io_catalog.py
"""
Input/Output cataloging for process documentation.

Manages inputs and outputs used throughout the process.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..core.logger import get_logger
from ..extraction.schemas import InputOutput, IOType

logger = get_logger(__name__)


@dataclass
class IOUsage:
    """Tracks where an I/O is used."""

    step_numbers: List[int] = field(default_factory=list)
    usage_type: List[str] = field(default_factory=list)  # "input" or "output"

    def add_usage(
        self,
        step_number: int,
        usage: str = "input",
    ) -> None:
        """Record I/O usage."""
        self.step_numbers.append(step_number)
        self.usage_type.append(usage)


class IOCatalog:
    """Catalog of inputs and outputs."""

    def __init__(self):
        """Initialize I/O catalog."""
        self.inputs: Dict[str, InputOutput] = {}
        self.outputs: Dict[str, InputOutput] = {}
        self.usage: Dict[str, IOUsage] = {}

    def add_input(
        self,
        io: InputOutput,
        step_number: Optional[int] = None,
    ) -> None:
        """
        Add an input.

        Args:
            io: Input to add
            step_number: Optional step where used
        """
        key = self._make_key(io)

        if key not in self.inputs:
            self.inputs[key] = io
            self.usage[key] = IOUsage()
            logger.debug(f"Added input: {io.name}")

        if step_number:
            self.usage[key].add_usage(step_number, "input")

    def add_output(
        self,
        io: InputOutput,
        step_number: Optional[int] = None,
    ) -> None:
        """
        Add an output.

        Args:
            io: Output to add
            step_number: Optional step where produced
        """
        key = self._make_key(io)

        if key not in self.outputs:
            self.outputs[key] = io
            if key not in self.usage:
                self.usage[key] = IOUsage()
            logger.debug(f"Added output: {io.name}")

        if step_number:
            self.usage[key].add_usage(step_number, "output")

    def get_input(self, name: str) -> Optional[InputOutput]:
        """Get input by name."""
        for key, io in self.inputs.items():
            if io.name.lower() == name.lower():
                return io
        return None

    def get_output(self, name: str) -> Optional[InputOutput]:
        """Get output by name."""
        for key, io in self.outputs.items():
            if io.name.lower() == name.lower():
                return io
        return None

    def list_inputs(self) -> List[InputOutput]:
        """List all inputs."""
        return list(self.inputs.values())

    def list_outputs(self) -> List[InputOutput]:
        """List all outputs."""
        return list(self.outputs.values())

    def list_all(self) -> List[InputOutput]:
        """List all I/O."""
        return self.list_inputs() + self.list_outputs()

    def get_io_for_step(self, step_number: int) -> Dict[str, List[InputOutput]]:
        """Get I/O used in a specific step."""
        result: Dict[str, List[InputOutput]] = {"inputs": [], "outputs": []}

        for key, usage in self.usage.items():
            if step_number in usage.step_numbers:
                idx = usage.step_numbers.index(step_number)
                io_type = usage.usage_type[idx]

                if io_type == "input" and key in self.inputs:
                    result["inputs"].append(self.inputs[key])
                elif io_type == "output" and key in self.outputs:
                    result["outputs"].append(self.outputs[key])

        return result

    def to_dict(self) -> Dict[str, Any]:
        """Convert catalog to dictionary."""
        return {
            "inputs": [io.to_dict() for io in self.inputs.values()],
            "outputs": [io.to_dict() for io in self.outputs.values()],
            "total_inputs": len(self.inputs),
            "total_outputs": len(self.outputs),
        }

    def _make_key(self, io: InputOutput) -> str:
        """Create unique key for I/O."""
        return f"{io.name.lower()}:{io.io_type.value}"

    def deduplicate(self) -> None:
        """Remove duplicate I/O entries."""
        # Inputs
        seen_inputs: Dict[str, InputOutput] = {}
        for key, io in list(self.inputs.items()):
            name_key = io.name.lower()
            if name_key in seen_inputs:
                # Merge usage
                if key in self.usage:
                    if name_key in self.usage:
                        self.usage[name_key].step_numbers.extend(
                            self.usage[key].step_numbers
                        )
                        self.usage[name_key].usage_type.extend(
                            self.usage[key].usage_type
                        )
                    else:
                        self.usage[name_key] = self.usage[key]
                del self.inputs[key]
            else:
                seen_inputs[name_key] = io

        # Outputs
        seen_outputs: Dict[str, InputOutput] = {}
        for key, io in list(self.outputs.items()):
            name_key = io.name.lower()
            if name_key in seen_outputs:
                if key in self.usage:
                    if name_key in self.usage:
                        self.usage[name_key].step_numbers.extend(
                            self.usage[key].step_numbers
                        )
                        self.usage[name_key].usage_type.extend(
                            self.usage[key].usage_type
                        )
                    else:
                        self.usage[name_key] = self.usage[key]
                del self.outputs[key]
            else:
                seen_outputs[name_key] = io