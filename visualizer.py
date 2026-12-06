"""Terminal presentation for map state and drone movements."""

from __future__ import annotations

from models import Zone


class TerminalVisualizer:
    """Render optional colored terminal feedback."""

    def render_zone(self, zone: Zone) -> str:
        """Format one zone for terminal display."""
        label = f"{zone.name} ({zone.x}, {zone.y})"
        if zone.color is None:
            return label
        return f"\033[36m{label}\033[0m"

    def render_turn(self, turn_number: int, movements: list[str]) -> str:
        """Format one visual turn summary."""
        return f"Turn {turn_number}: {' '.join(movements)}"
