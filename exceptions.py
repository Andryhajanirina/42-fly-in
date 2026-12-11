"""Application-specific exceptions."""


class MapParsingError(ValueError):
    """Represent an invalid map declaration and its source line.

    Attributes:
        line_number: Line number of the invalid declaration, or zero when
            the error applies to the file as a whole.
    """

    def __init__(self, line_number: int, message: str) -> None:
        """Initialize a parsing error with source-line context.

        Args:
            line_number: Line number where the error was detected.
            message: Explanation of the syntax or validation error.
        """
        self.line_number = line_number
        super().__init__(f"Line {line_number}: {message}")


class SimulationError(RuntimeError):
    """Represent an invalid or stalled simulation state.

    This exception is raised when the engine cannot continue while
    following the movement rules.
    """
