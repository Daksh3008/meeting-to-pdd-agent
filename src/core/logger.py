# src/core/logger.py
"""
Centralized logging with Rich console output.

Provides beautiful, formatted logging for the Meeting to PDD Agent.
"""

import logging
import sys
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.logging import RichHandler
from rich.theme import Theme

# Custom theme for consistent styling
RICH_THEME = Theme({
    "info": "cyan",
    "warning": "yellow",
    "error": "red bold",
    "critical": "red bold reverse",
    "success": "green",
    "debug": "dim",
})

# Global console instance
_console: Optional[Console] = None


def get_console() -> Console:
    """Get or create the global Rich console instance."""
    global _console
    if _console is None:
        _console = Console(theme=RICH_THEME, stderr=False)
    return _console


def get_error_console() -> Console:
    """Get console for error output."""
    return Console(theme=RICH_THEME, stderr=True)


class ColoredFormatter(logging.Formatter):
    """Custom formatter with color support for file logs."""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors."""
        # Add emoji indicators based on level
        level_emojis = {
            "DEBUG": "🔍",
            "INFO": "ℹ️",
            "WARNING": "⚠️",
            "ERROR": "❌",
            "CRITICAL": "🚨",
        }
        record.emoji = level_emojis.get(record.levelname, "")
        return super().format(record)


def setup_logging(
    level: str = "INFO",
    log_file: Optional[str] = None,
    log_to_console: bool = True,
    format_string: Optional[str] = None,
) -> logging.Logger:
    """
    Set up centralized logging with Rich console output.

    Args:
        level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Optional path to log file
        log_to_console: Whether to log to console
        format_string: Custom format string

    Returns:
        Configured root logger
    """
    # Get root logger for our package
    logger = logging.getLogger("meeting_to_pdd")
    logger.setLevel(getattr(logging, level.upper()))
    
    # Clear existing handlers
    logger.handlers = []

    # Default format string
    if format_string is None:
        format_string = "%(emoji)s %(asctime)s | %(name)s | %(levelname)s | %(message)s"

    # Console handler with Rich
    if log_to_console:
        rich_handler = RichHandler(
            console=get_console(),
            rich_tracebacks=True,
            tracebacks_show_locals=True,
            markup=True,
            show_time=True,
            show_path=True,
        )
        rich_handler.setLevel(getattr(logging, level.upper()))
        rich_formatter = logging.Formatter(
            "%(message)s",
            datefmt="[%X]",
        )
        rich_handler.setFormatter(rich_formatter)
        logger.addHandler(rich_handler)

    # File handler
    if log_file:
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        
        file_handler = logging.FileHandler(log_file, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)  # Always log debug to file
        file_formatter = ColoredFormatter(format_string)
        file_handler.setFormatter(file_formatter)
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """
    Get a logger instance with the given name.

    Args:
        name: Logger name (typically __name__)

    Returns:
        Configured logger instance
    """
    return logging.getLogger(f"meeting_to_pdd.{name}")


class ProgressTracker:
    """Track progress of long-running operations with Rich."""

    def __init__(self, console: Optional[Console] = None):
        self.console = console or get_console()
        self.tasks: dict = {}

    def log_step(self, message: str, style: str = "info") -> None:
        """Log a processing step."""
        self.console.print(f"[bold {style}]▶[/bold {style}] {message}")

    def log_success(self, message: str) -> None:
        """Log a successful operation."""
        self.console.print(f"[bold green]✓[/bold green] {message}")

    def log_warning(self, message: str) -> None:
        """Log a warning."""
        self.console.print(f"[bold yellow]⚠[/bold yellow] {message}")

    def log_error(self, message: str) -> None:
        """Log an error."""
        self.console.print(f"[bold red]✗[/bold red] {message}")

    def log_info(self, message: str) -> None:
        """Log info message."""
        self.console.print(f"[dim]ℹ {message}[/dim]")


# Global progress tracker
_progress_tracker: Optional[ProgressTracker] = None


def get_progress_tracker() -> ProgressTracker:
    """Get or create global progress tracker."""
    global _progress_tracker
    if _progress_tracker is None:
        _progress_tracker = ProgressTracker()
    return _progress_tracker
