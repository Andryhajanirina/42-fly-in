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
        self._turn_count = 0

        try:
            pathfinder = PathFinder(graph)
            candidate_routes = pathfinder.find_routes(
                start, end, max_routes=min(12, drone_count)
            )
        except ValueError as error:
            raise SimulationError(str(error)) from error

        self._routes = self._distribute_routes(
            candidate_routes, drone_count
        )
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

    def _distribute_routes(
        self, routes: list[list[str]], drone_count: int
    ) -> dict[int, list[str]]:
        """Assign routes by minimizing estimated resource queue delays."""
        zone_load: dict[str, int] = {}
        link_load: dict[tuple[str, str], int] = {}
        assignments: dict[int, list[str]] = {}

        for drone_id in range(1, drone_count + 1):
            def route_score(
                route: list[str],
            ) -> tuple[int, int, int, tuple[str, ...]]:
                max_delay, total_delay = self._route_delays(
                    route, zone_load, link_load
                )
                route_cost = self._route_cost(route)
                return (
                    route_cost + max_delay,
                    total_delay,
                    route_cost,
                    tuple(route),
                )

            best_route = min(routes, key=route_score)
            assignments[drone_id] = list(best_route)

            for zone_name in best_route[1:-1]:
                zone_load[zone_name] = zone_load.get(zone_name, 0) + 1
            for first, second in zip(best_route, best_route[1:]):
                key = (min(first, second), max(first, second))
                link_load[key] = link_load.get(key, 0) + 1

        return assignments

    def _route_cost(self, route: list[str]) -> int:
        """Calculate the movement cost of entering each route zone."""
        return sum(
            self._graph.zones[zone_name].movement_cost
            for zone_name in route[1:]
        )

    def _route_delays(
        self,
        route: list[str],
        zone_load: dict[str, int],
        link_load: dict[tuple[str, str], int],
    ) -> tuple[int, int]:
        """Estimate the maximum and cumulative queue delays for a route."""
        max_delay = 0
        total_delay = 0

        for zone_name in route[1:-1]:
            zone = self._graph.zones[zone_name]
            workload = zone_load.get(zone_name, 0)
            delay = workload * zone.movement_cost // zone.max_drones
            max_delay = max(max_delay, delay)
            total_delay += delay

        for first, second in zip(route, route[1:]):
            key = (min(first, second), max(first, second))
            connection = self._graph.get_connection(first, second)
            workload = link_load.get(key, 0)
            delay = workload // connection.max_link_capacity
            max_delay = max(max_delay, delay)
            total_delay += delay

        return max_delay, total_delay

    @property
    def graph(self) -> ZoneGraph:
        """Expose the network for presentation layers."""
        return self._graph

    @property
    def drones(self) -> list[Drone]:
        """Return the drones in this simulation."""
        return self._drones

    @property
    def turn_count(self) -> int:
        """Return the number of completed simulation turns."""
        return self._turn_count

    @property
    def is_complete(self) -> bool:
        """Return whether every drone has reached the destination."""
        return all(drone.delivered for drone in self._drones)

    def step(self) -> list[str]:
        """Advance the simulation by one turn and return its movements."""
        if self.is_complete:
            return []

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

        self._turn_count += 1
        return movements

    def run(self) -> list[list[str]]:
        """Advance turns until all drones are delivered or progress stops."""
        turns: list[list[str]] = []
        while not self.is_complete:
            turns.append(self.step())
        return turns
