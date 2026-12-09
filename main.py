"""Command-line entry point for the Fly-in simulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from exceptions import MapParsingError, SimulationError
from map_parser import MapParser
from scheduler import TurnScheduler
from simulation import DroneSimulation


class FlyInApplication:
    """Configure and launch the application."""

    def __init__(self) -> None:
        """Create the command-line argument parser."""
        self._parser = argparse.ArgumentParser(
            description="Simulate drones travelling through a zone network."
        )
        self._parser.add_argument(
            "map_file",
            type=Path,
            help="Path to the map file to simulate.",
        )
        self._parser.add_argument(
            "--gui",
            action="store_true",
            help="Display the simulation in an animated Pygame window.",
        )

    def _create_simulation(self, map_file: Path) -> DroneSimulation:
        """Parse a map and create a fresh simulation instance."""
        drone_count, graph, start, end = MapParser().parse_file(map_file)
        return DroneSimulation(
            graph, drone_count, start, end, TurnScheduler(graph)
        )

    def run(self, arguments: list[str] | None = None) -> int:
        """Run the application and return its exit status."""
        parsed = self._parser.parse_args(arguments)

        try:
            if parsed.gui:
                from pygame_visualizer import PygameVisualizer

                visualizer = PygameVisualizer()
                visualizer.run(
                    lambda: self._create_simulation(parsed.map_file)
                )
            else:
                simulation = self._create_simulation(parsed.map_file)
                for movements in simulation.run():
                    print(" ".join(movements))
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
    """Start the command-line application."""
    return FlyInApplication().run()


if __name__ == "__main__":
    sys.exit(main())
