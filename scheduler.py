"""Conflict-aware turn scheduling for multiple drones."""

from __future__ import annotations

from graph import ZoneGraph
from models import Drone


class TurnScheduler:
    """Schedule simultaneous moves under zone and link capacity limits."""

    def __init__(self, graph: ZoneGraph) -> None:
        """Store the graph used to validate movement."""
        self._graph = graph

    def schedule_turn(self, drones: list[Drone]) -> list[str]:
        """Return the movement records for one simulation turn."""
        raise NotImplementedError("Turn scheduler implementation is pending.")
