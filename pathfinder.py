"""Candidate route search for the zone graph."""

from __future__ import annotations

import heapq

from graph import ZoneGraph
from models import ZoneType


class PathFinder:
    """Find valid routes while accounting for zone movement costs."""

    def __init__(self, graph: ZoneGraph) -> None:
        """Store the graph to search."""
        self._graph = graph

    def find_route(self, start: str, end: str) -> list[str]:
        """Renvoie le meilleur itinéraire entre deux zones.

        Args:
            start: Nom de la zone de départ.
            end: Nom de la zone d'arrivée.

        Returns:
            Le chemin de coût minimal. Les zones prioritaires départagent
            les chemins de même coût.

        Raises:
            ValueError: Si une zone est inconnue, bloquée ou inaccessible.
        """
        return self.find_routes(start, end, max_routes=1)[0]

    def find_routes(
        self, start: str, end: str, max_routes: int = 8
    ) -> list[list[str]]:
        """Recherche plusieurs itinéraires simples classés par coût.

        Args:
            start: Nom de la zone de départ.
            end: Nom de la zone d'arrivée.
            max_routes: Nombre maximal d'itinéraires à renvoyer.

        Returns:
            Une liste de chemins distincts, chacun représenté par une liste
            ordonnée de noms de zones.

        Raises:
            ValueError: Si max_routes est invalide, si une zone est inconnue
                ou bloquée, ou si aucun chemin n'existe.
        """
        if max_routes <= 0:
            raise ValueError("max_routes must be a positive integer")
        if start not in self._graph.zones:
            raise ValueError(f"Unknown start zone: {start}")
        if end not in self._graph.zones:
            raise ValueError(f"Unknown end zone: {end}")

        start_zone = self._graph.zones[start]
        end_zone = self._graph.zones[end]
        if start_zone.zone_type is ZoneType.BLOCKED:
            raise ValueError(f"Start zone is blocked: {start}")
        if end_zone.zone_type is ZoneType.BLOCKED:
            raise ValueError(f"End zone is blocked: {end}")
        if start == end:
            return [[start]]

        # Positive movement costs let uniform-cost search emit complete
        # simple paths in increasing cost order without revisiting zones.
        queue: list[tuple[int, int, tuple[str, ...], str]] = [
            (0, 0, (start,), start)
        ]
        routes: list[list[str]] = []
        expansions = 0
        max_expansions = 50000

        while queue and len(routes) < max_routes:
            cost, priority_score, path, current = heapq.heappop(queue)
            if current == end:
                routes.append(list(path))
                continue

            for neighbor in self._graph.neighbors(current):
                if neighbor in path:
                    continue
                zone = self._graph.zones[neighbor]
                if zone.zone_type is ZoneType.BLOCKED:
                    continue

                next_path = path + (neighbor,)
                next_cost = cost + zone.movement_cost
                next_priority = priority_score
                if zone.zone_type is ZoneType.PRIORITY:
                    next_priority -= 1
                heapq.heappush(
                    queue,
                    (next_cost, next_priority, next_path, neighbor),
                )
                expansions += 1
                if expansions >= max_expansions:
                    break
            if expansions >= max_expansions:
                break

        if not routes:
            raise ValueError(f"No route from '{start}' to '{end}'")
        return routes
