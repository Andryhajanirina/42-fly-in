"""Candidate route search for the zone graph."""

from __future__ import annotations

from graph import ZoneGraph


class PathFinder:
    """Find valid routes while accounting for zone movement costs."""

    def __init__(self, graph: ZoneGraph) -> None:
        """Store the graph to search."""
        self._graph = graph

    def find_route(self, start: str, end: str) -> list[str]:
        """Return a candidate route from start to end."""
        raise NotImplementedError("Pathfinding implementation is pending.")
