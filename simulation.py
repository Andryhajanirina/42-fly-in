""""State and lifecycle of a complete drone simulation."""

from __future__ import annotations

from graph import ZoneGraph
from models import Drone
from scheduler import TurnScheduler


class DroneSimulation:
    """Run drones from the start zone to the destination."""

    def __init__(
        self,
        graph: ZoneGraph,
        drone_count: int,
        start: str,
        end: str,
        scheduler: TurnScheduler,
    ) -> None:
        """Create the simulation and its initial drone fleet."""
        self._graph = graph
        self._drone_count = drone_count
        self._start = start
        self._end = end
        self._scheduler = scheduler
        self._drones = [
            Drone(drone_id=number, current_zone=start)
            for number in range(1, drone_count + 1)
        ]

    @property
    def drones(self) -> list[Drone]:
        """Return the drones in this simulation."""
        return self._drones

    def run(self) -> list[list[str]]:
        """Advance turns until all drones are delivered."""
        raise NotImplementedError(
            "Simulation engine implementation is pending."
        )
