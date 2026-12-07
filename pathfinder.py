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
        """Return the lowest-cost route, preferring priority zones on ties."""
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
            return [start]

        # The score minimizes movement turns first, then maximizes the
        # number of priority zones used. The path tuple makes ties stable.
        initial_score = (0, 0, (start,))
        best_scores: dict[str, tuple[int, int, tuple[str, ...]]] = {
            start: initial_score
        }
        queue: list[tuple[int, int, tuple[str, ...], str]] = [
            (0, 0, (start,), start)
        ]

        while queue:
            cost, priority_score, path, current = heapq.heappop(queue)
            score = (cost, priority_score, path)
            if best_scores.get(current) != score:
                continue
            if current == end:
                return list(path)

            for neighbor in self._graph.neighbors(current):
                zone = self._graph.zones[neighbor]
                if zone.zone_type is ZoneType.BLOCKED:
                    continue

                next_cost = cost + zone.movement_cost
                next_priority = priority_score
                if zone.zone_type is ZoneType.PRIORITY:
                    next_priority -= 1
                next_path = path + (neighbor,)
                next_score = (next_cost, next_priority, next_path)
                previous_score = best_scores.get(neighbor)
                if previous_score is None or next_score < previous_score:
                    best_scores[neighbor] = next_score
                    heapq.heappush(
                        queue,
                        (next_cost, next_priority, next_path, neighbor),
                    )

        raise ValueError(f"No route from '{start}' to '{end}'")
