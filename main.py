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

    def run(self, arguments: list[str] | None = None) -> int:
        """Run the application and return its exit status."""
        parsed = self._parser.parse_args(arguments)

        try:
            drone_count, graph, start, end = MapParser().parse_file(
                parsed.map_file
            )
            scheduler = TurnScheduler(graph)
            simulation = DroneSimulation(
                graph, drone_count, start, end, scheduler
            )
            for movements in simulation.run():
                print(" ".join(movements))
        except (MapParsingError, SimulationError, ValueError) as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1

        return 0


def main() -> int:
    """Start the command-line application."""
    return FlyInApplication().run()


if __name__ == "__main__":
    sys.exit(main())
