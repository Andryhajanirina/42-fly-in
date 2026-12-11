"""Format simulation information for terminal output."""

from __future__ import annotations

import os
import sys

from models import Zone


class TerminalVisualizer:
    """Format zones and movements for readable terminal output."""

    _RESET = "\033[0m"
    _BOLD_CYAN = "\033[1;36m"
    _GREEN = "\033[32m"
    _YELLOW = "\033[33m"
    _CYAN = "\033[36m"

    def __init__(self, use_color: bool | None = None) -> None:
        """Configure whether ANSI colors are used.

        Args:
            use_color: Force colors on or off. If None, colors are enabled
                only when standard output is a terminal and NO_COLOR is not
                set in the environment.
        """
        if use_color is None:
            self._use_color = (
                sys.stdout.isatty() and "NO_COLOR" not in os.environ
            )
        else:
            self._use_color = use_color

    def render_zone(self, zone: Zone) -> str:
        """Format a zone's name and coordinates.

        Args:
            zone: Network zone to display.

        Returns:
            The zone name and coordinates, optionally with color codes.
        """
        label = f"{zone.name} ({zone.x}, {zone.y})"
        if not self._use_color:
            return label
        return f"{self._CYAN}{label}{self._RESET}"

    def render_turn(self, turn_number: int, movements: list[str]) -> str:
        """Format the movements completed during a simulation turn.

        Drone identifiers are displayed in cyan, normal destinations in
        green, and restricted-link crossings in yellow. No ANSI escape
        sequences are included when colors are disabled, keeping output
        safe for scripts and redirected command output.

        Args:
            turn_number: Number of the turn that just finished.
            movements: Movements produced by the scheduler.

        Returns:
            A single line containing the turn's movements.
        """
        if not self._use_color:
            return " ".join(movements)

        colored = []
        for movement in movements:
            drone, separator, destination = movement.partition("-")
            if not separator:
                colored.append(movement)
                continue

            color = self._YELLOW if "-" in destination else self._GREEN
            colored.append(
                f"{self._BOLD_CYAN}{drone}{self._RESET}-"
                f"{color}{destination}{self._RESET}"
            )

        heading = f"{self._BOLD_CYAN}Tour {turn_number:02d}{self._RESET}"
        return f"{heading}  " + "  ".join(colored)
