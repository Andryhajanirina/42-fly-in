"""Application-specific exceptions."""


class MapParsingError(ValueError):
    """Report an invalid map declaration with its source line."""

    def __init__(self, line_number: int, message: str) -> None:
        """Initialize a line-aware parsing error."""
        self.line_number = line_number
        super().__init__(f"Line {line_number}: {message}")


class SimulationError(RuntimeError):
    """Report an invalid or stalled simulation state."""
