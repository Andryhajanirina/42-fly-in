"""State and lifecycle of a complete drone simulation."""

from __future__ import annotations

from copy import deepcopy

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
        """Initialize the network, routes, and drone fleet.

        Args:
            graph: Graph containing the map zones and connections.
            drone_count: Number of drones to route through the network.
            start: Name of the starting zone.
            end: Name of the destination zone.
            scheduler: Scheduler that applies movement rules.

        Raises:
            ValueError: If the drone count is not strictly positive.
            SimulationError: If no valid route can be found.
        """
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
        """Assign a route to each drone, then refine the distribution.

        Args:
            routes: Candidate routes found by the pathfinder.
            drone_count: Number of drones to assign routes to.

        Returns:
            Dictionary mapping each drone identifier to its assigned route.
        """
        zone_load: dict[str, int] = {}
        link_load: dict[tuple[str, str], int] = {}
        assignments: dict[int, list[str]] = {}

        def route_score(
            route: list[str],
        ) -> tuple[int, int, int, int, tuple[str, ...]]:
            max_delay, total_delay = self._route_delays(
                route, zone_load, link_load
            )
            route_cost = self._route_cost(route)
            return (
                route_cost + max_delay + total_delay // 2,
                max_delay,
                total_delay,
                route_cost,
                tuple(route),
            )

        for drone_id in range(1, drone_count + 1):
            best_route = min(routes, key=route_score)
            assignments[drone_id] = list(best_route)

            for zone_name in best_route[1:-1]:
                zone_load[zone_name] = zone_load.get(zone_name, 0) + 1
            for first, second in zip(best_route, best_route[1:]):
                key = (min(first, second), max(first, second))
                link_load[key] = link_load.get(key, 0) + 1

        return self._optimize_routes(assignments, routes)

    def _optimize_routes(
        self,
        assignments: dict[int, list[str]],
        routes: list[list[str]],
    ) -> dict[int, list[str]]:
        """Reduce the fleet completion time through local optimization.

        Each candidate assignment is evaluated using copies of the actual
        graph and scheduler. A change is kept only if it strictly improves
        the fleet score.

        Args:
            assignments: Initial route assignment for each drone.
            routes: List of available candidate routes.

        Returns:
            An assignment that scores at least as well as the initial
            assignment in the simulation.
        """
        best_assignments = {
            drone_id: list(route)
            for drone_id, route in assignments.items()
        }
        best_score = self._evaluate_assignment(best_assignments)

        # A second pass catches improvements made possible by earlier moves.
        for _ in range(2):
            pass_improved = False
            for drone_id in range(1, self._drone_count + 1):
                drone_best_route = best_assignments[drone_id]
                drone_best_score = best_score

                for route in routes:
                    if route == drone_best_route:
                        continue
                    candidate = {
                        number: list(assigned_route)
                        for number, assigned_route
                        in best_assignments.items()
                    }
                    candidate[drone_id] = list(route)
                    score = self._evaluate_assignment(candidate)
                    if score < drone_best_score:
                        drone_best_route = list(route)
                        drone_best_score = score

                if drone_best_score < best_score:
                    best_assignments[drone_id] = drone_best_route
                    best_score = drone_best_score
                    pass_improved = True

            if not pass_improved:
                break

        return best_assignments

    def _evaluate_assignment(
        self, assignments: dict[int, list[str]]
    ) -> tuple[int, int]:
        """Simulate a route assignment and calculate its delivery score.

        Args:
            assignments: Selected route for each drone.

        Returns:
            A tuple containing the final drone delivery turn and the sum
            of individual arrival turns. A penalty is returned if the
            simulation stalls or exceeds the internal turn limit.
        """
        graph, scheduler = deepcopy((self._graph, self._scheduler))
        drones = [
            Drone(
                drone_id=number,
                current_zone=self._start,
                delivered=self._start == self._end,
            )
            for number in range(1, self._drone_count + 1)
        ]
        graph.zones[self._start].occupants.update(
            drone.drone_id for drone in drones
        )

        completion_times = {
            drone.drone_id: 0 for drone in drones if drone.delivered
        }
        turn_count = 0
        max_turns = 1000

        while not all(drone.delivered for drone in drones):
            movements = scheduler.schedule_turn(drones, assignments)
            if not movements:
                return (max_turns + 1, max_turns * self._drone_count)

            turn_count += 1
            for drone in drones:
                if drone.delivered and drone.drone_id not in completion_times:
                    completion_times[drone.drone_id] = turn_count

            if turn_count >= max_turns:
                return (max_turns + 1, max_turns * self._drone_count)

        return (turn_count, sum(completion_times.values()))

    def _route_cost(self, route: list[str]) -> int:
        """Calculate the total entry cost of the zones along a route.

        Args:
            route: Ordered sequence of zone names, including the start.

        Returns:
            Sum of the movement costs for all zones after the start.
        """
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
        """Estimate waiting time caused by zone and connection load.

        Args:
            route: Route whose load must be estimated.
            zone_load: Number of drones already assigned to each zone.
            link_load: Number of drones already assigned to each connection.

        Returns:
            Tuple containing the estimated maximum delay and total delay.
        """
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
        """Advance the simulation by one turn.

        Returns:
            List of movements completed during the turn.

        Raises:
            SimulationError: If no movement is possible while drones
                are still undelivered.
        """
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
        """Run turns until the entire fleet has been delivered.

        Returns:
            List of movement lists, with one entry for each executed turn.

        Raises:
            SimulationError: If the simulation can no longer make progress
                while some drones remain undelivered.
        """
        turns: list[list[str]] = []
        while not self.is_complete:
            turns.append(self.step())
        return turns
