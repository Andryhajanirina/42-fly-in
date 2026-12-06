"""Parser for Fly-in map files."""

from __future__ import annotations

from pathlib import Path

from graph import ZoneGraph


class MapParser:
    """Parse and validate the textual zone-network format."""

    def parse_file(self, file_path: Path) -> tuple[int, ZoneGraph, str, str]:
        """Return drone count, graph, start-zone name, and end-zone name."""
        raise NotImplementedError("Map parser implementation is pending.")
