""""Command-line entry point for the Fly-in simulation."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


class FlyInApplication:
    """Configure and launch the application."""

    def __init__(self) -> None:
        """Create the command-line argument parser."""
        self._parser = argparse.ArgumentParser(
            description="Simulate drones travelling through a zone network."
        )
        self._parser.add_argument(
            "map_file", nargs="?", type=Path, help="Path to the map file."
        )

    def run(self, arguments: list[str] | None = None) -> int:
        """Run the application and return its exit status."""
        self._parser.parse_args(arguments)
        print(
            "Fly-in scaffold created; simulation features "
            "are not implemented yet."
        )
        return 0


def main() -> int:
    """Start the command-line application."""
    return FlyInApplication().run()


if __name__ == "__main__":
    sys.exit(main())
