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
        """Initialise le réseau, les itinéraires et la flotte de drones.

        Args:
            graph: Graphe contenant les zones et les connexions de la carte.
            drone_count: Nombre de drones à faire circuler.
            start: Nom de la zone de départ.
            end: Nom de la zone d'arrivée.
            scheduler: Ordonnanceur qui applique les règles de déplacement.

        Raises:
            ValueError: Si le nombre de drones n'est pas strictement positif.
            SimulationError: Si aucun itinéraire valide ne peut être trouvé.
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
        """Attribue un itinéraire à chaque drone puis affine la répartition.

        Args:
            routes: Itinéraires candidats trouvés par le chercheur de chemins.
            drone_count: Nombre de drones à répartir.

        Returns:
            Dictionnaire associant chaque identifiant de drone à son
            itinéraire.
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
        """Réduit la durée totale de livraison par amélioration locale.

        Chaque attribution candidate est évaluée avec une copie du graphe et
        de l'ordonnanceur réels. Une modification n'est conservée que si elle
        améliore strictement le score de la flotte.

        Args:
            assignments: Attribution initiale des itinéraires par drone.
            routes: Liste des itinéraires candidats disponibles.

        Returns:
            Nouvelle attribution, au moins aussi bonne que l'attribution
            initiale selon le score de simulation.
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
        """Simule une attribution et calcule son score de livraison.

        Args:
            assignments: Itinéraire choisi pour chaque drone.

        Returns:
            Tuple contenant le tour de livraison du dernier drone et la somme
            des tours d'arrivée individuels. Une pénalité est renvoyée si la
            simulation se bloque ou dépasse la limite interne.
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
        """Calcule le coût total d'entrée des zones d'un itinéraire.

        Args:
            route: Suite ordonnée des noms de zones, départ inclus.

        Returns:
            Somme des coûts de déplacement des zones après le départ.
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
        """Estime l'attente due à la charge des zones et des connexions.

        Args:
            route: Itinéraire dont la charge doit être estimée.
            zone_load: Nombre de drones déjà affectés à chaque zone.
            link_load: Nombre de drones déjà affectés à chaque connexion.

        Returns:
            Tuple contenant le délai estimé maximal et le total des délais.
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
        """Fait avancer la simulation d'un tour.

        Returns:
            Liste des déplacements effectués pendant le tour.

        Raises:
            SimulationError: Si aucun déplacement n'est possible alors que
                des drones ne sont pas encore arrivés.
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
        """Exécute les tours jusqu'à la livraison de toute la flotte.

        Returns:
            Liste des déplacements, avec une entrée par tour exécuté.

        Raises:
            SimulationError: Si la simulation ne peut plus faire progresser
                les drones alors que certains restent à livrer.
        """
        turns: list[list[str]] = []
        while not self.is_complete:
            turns.append(self.step())
        return turns
