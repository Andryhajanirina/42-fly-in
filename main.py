"""Command-line entry point for the Fly-in simulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from exceptions import MapParsingError, SimulationError
from map_parser import MapParser
from scheduler import TurnScheduler
from simulation import DroneSimulation
from visualizer import TerminalVisualizer


class FlyInApplication:
    """Configure and run the application in terminal or graphical mode."""

    def __init__(self) -> None:
        """Initialize the command-line arguments accepted by the\n        application."""
        self._parser = argparse.ArgumentParser(
            description=(
                "Simule le déplacement de drones dans un réseau de zones."
            ),
        )
        self._parser.add_argument(
            "map_file",
            type=Path,
            help="Chemin vers le fichier de carte à simuler.",
        )
        self._parser.add_argument(
            "--gui",
            action="store_true",
            help="Affiche la simulation animée dans une fenêtre Pygame.",
        )

    def _create_simulation(self, map_file: Path) -> DroneSimulation:
        """Load a map and create a new simulation.

        Args:
            map_file: Path to the file describing the zone network.

        Returns:
            An initialized simulation with its drone fleet and scheduler.

        Raises:
            MapParsingError: If the file is missing or its syntax is invalid.
            SimulationError: If no usable route can be created.
        """
        drone_count, graph, start, end = MapParser().parse_file(map_file)
        return DroneSimulation(
            graph, drone_count, start, end, TurnScheduler(graph)
        )

    def run(self, arguments: list[str] | None = None) -> int:
        """Run the selected mode and return the process exit code.

        Args:
            arguments: Optional CLI arguments. If None, sys.argv is used.

        Returns:
            0 if execution succeeds, or 1 if an error occurs.
        """
        parsed = self._parser.parse_args(arguments)

        try:
            if parsed.gui:
                from pygame_visualizer import PygameVisualizer

                pygame_visualizer = PygameVisualizer()
                pygame_visualizer.run(
                    lambda: self._create_simulation(parsed.map_file)
                )
            else:
                simulation = self._create_simulation(parsed.map_file)
                terminal_visualizer = TerminalVisualizer()
                for turn_number, movements in enumerate(
                    simulation.run(), start=1
                ):
                    if movements:
                        print(
                            terminal_visualizer.render_turn(
                                turn_number, movements
                            )
                        )
        except (
            MapParsingError,
            SimulationError,
            ValueError,
            RuntimeError,
        ) as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1

        return 0


def main() -> int:
    """Start the application.

    Returns:
        The application exit code.
    """
    return FlyInApplication().run()


if __name__ == "__main__":
    sys.exit(main())
