"""Conflict-aware turn scheduling for multiple drones."""

from __future__ import annotations

from graph import ZoneGraph
from models import Drone, ZoneType


class TurnScheduler:
    """Schedule simultaneous moves under zone and link capacity limits."""

    def __init__(self, graph: ZoneGraph) -> None:
        """Store the graph and initialize restricted-zone reservations."""
        self._graph = graph
        self._reservations: dict[str, int] = {}

    def schedule_turn(
        self,
        drones: list[Drone],
        routes: dict[int, list[str]],
    ) -> list[str]:
        """Exécute un tour de déplacements en respectant les capacités.

        Args:
            drones: Drones présents dans la simulation.
            routes: Itinéraire attribué à chaque identifiant de drone.

        Returns:
            Liste des déplacements réalisés pendant ce tour.

        Raises:
            ValueError: Si un drone ne possède pas d'itinéraire valide.
            RuntimeError: Si l'état d'un transit est incohérent.
        """
        movements: list[str] = []
        arrived = self._complete_transits(drones, movements)

        candidates: list[tuple[Drone, str]] = []
        for drone in sorted(drones, key=lambda item: item.drone_id):
            if (
                drone.delivered
                or drone.transit_connection is not None
                or drone.drone_id in arrived
            ):
                continue
            route = routes.get(drone.drone_id)
            if route is None:
                raise ValueError(f"Missing route for {drone.label}")
            try:
                position = route.index(drone.current_zone)
            except ValueError as error:
                raise ValueError(
                    f"Current zone for {drone.label} is not on its route"
                ) from error
            if position + 1 < len(route):
                candidates.append((drone, route[position + 1]))

        active_links: dict[str, int] = {}
        for drone in drones:
            if drone.transit_connection is not None:
                active_links[drone.transit_connection] = (
                    active_links.get(drone.transit_connection, 0) + 1
                )

        incoming_pressure: dict[str, int] = {}
        for _, destination in candidates:
            incoming_pressure[destination] = (
                incoming_pressure.get(destination, 0) + 1
            )
        candidates.sort(
            key=lambda item: (
                -incoming_pressure.get(item[0].current_zone, 0),
                -len(self._graph.zones[item[0].current_zone].occupants),
                item[0].drone_id,
            )
        )
        projected = {
            name: len(zone.occupants)
            for name, zone in self._graph.zones.items()
        }
        accepted: list[tuple[Drone, str, str, bool]] = []

        pending = list(candidates)
        while pending:
            deferred: list[tuple[Drone, str]] = []
            progress = False
            for drone, destination in pending:
                source = drone.current_zone
                connection = self._graph.get_connection(source, destination)
                link_name = connection.name
                if (
                    active_links.get(link_name, 0)
                    >= connection.max_link_capacity
                ):
                    deferred.append((drone, destination))
                    continue

                target = self._graph.zones[destination]
                restricted = target.zone_type is ZoneType.RESTRICTED
                reserved = self._reservations.get(destination, 0)
                if (
                    not target.is_start
                    and not target.is_end
                    and projected[destination] + reserved
                    >= target.max_drones
                ):
                    deferred.append((drone, destination))
                    continue

                projected[source] -= 1
                if not target.is_start and not target.is_end:
                    projected[destination] += 1
                accepted.append((drone, destination, link_name, restricted))
                active_links[link_name] = active_links.get(link_name, 0) + 1
                progress = True

            if not progress:
                break
            pending = deferred

        for drone, destination, link_name, restricted in accepted:
            source = drone.current_zone
            self._graph.zones[source].occupants.discard(drone.drone_id)
            if restricted:
                drone.transit_connection = link_name
                drone.transit_destination = destination
                drone.transit_remaining = 1
                self._reservations[destination] = (
                    self._reservations.get(destination, 0) + 1
                )
                movements.append(f"{drone.label}-{link_name}")
            else:
                drone.current_zone = destination
                self._graph.zones[destination].occupants.add(drone.drone_id)
                movements.append(f"{drone.label}-{destination}")
                if self._graph.zones[destination].is_end:
                    drone.delivered = True

        return movements

    def _complete_transits(
        self, drones: list[Drone], movements: list[str]
    ) -> set[int]:
        """Termine les transits arrivés à échéance.

        Args:
            drones: Drones dont l'état de transit doit être vérifié.
            movements: Liste des déplacements du tour, complétée à l'arrivée.

        Returns:
            Ensemble des identifiants des drones qui viennent d'arriver.

        Raises:
            RuntimeError: Si un drone en transit n'a pas de destination.
        """
        arrived: set[int] = set()
        for drone in sorted(drones, key=lambda item: item.drone_id):
            if drone.transit_connection is None:
                continue
            if drone.transit_remaining > 0:
                drone.transit_remaining -= 1
            if drone.transit_remaining != 0:
                continue

            destination = drone.transit_destination
            if destination is None:
                raise RuntimeError(
                    f"{drone.label} has a transit connection "
                    "without a destination"
                )
            self._reservations[destination] -= 1
            if self._reservations[destination] == 0:
                del self._reservations[destination]
            drone.current_zone = destination
            drone.transit_connection = None
            drone.transit_destination = None
            self._graph.zones[destination].occupants.add(drone.drone_id)
            movements.append(f"{drone.label}-{destination}")
            arrived.add(drone.drone_id)
            if self._graph.zones[destination].is_end:
                drone.delivered = True
        return arrived
