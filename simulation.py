"""State and lifecycle of a complete drone simulation."""

from __future__ import annotations

from graph import ZoneGraph
from models import Drone
from pathfinder import PathFinder
from scheduler import TurnScheduler
from exceptions import SimulationError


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
        if drone_count <= 0:
            raise ValueError("drone_count must be a positive integer")

        self._graph = graph
        self._drone_count = drone_count
        self._start = start
        self._end = end
        self._scheduler = scheduler

        try:
            route = PathFinder(graph).find_route(start, end)
        except ValueError as error:
            raise SimulationError(str(error)) from error

        self._routes = {
            drone_id: list(route)
            for drone_id in range(1, drone_count + 1)
        }
        self._drones = [
            Drone(
                drone_id=number,
                current_zone=start,
                delivered=start == end,
            )
            for number in range(1, drone_count + 1)
        ]
        self._graph.zones[start].occupants.update(
            drone.drone_id for drone in self._drones
        )

    @property
    def drones(self) -> list[Drone]:
        """Return the drones in this simulation."""
        return self._drones

    def run(self) -> list[list[str]]:
        """Advance turns until all drones are delivered or progress stops."""
        turns: list[list[str]] = []
        while not all(drone.delivered for drone in self._drones):
            movements = self._scheduler.schedule_turn(
                self._drones, self._routes
            )
            if not movements:
                waiting = [
                    drone.label
                    for drone in self._drones
                    if not drone.delivered
                ]
                labels = ", ".join(waiting)
                raise SimulationError(
                    f"Simulation stalled; drones not delivered: {labels}"
                )
            turns.append(movements)
        return turns
