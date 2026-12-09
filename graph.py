"""Adjacency-list graph implementation without graph libraries."""

from __future__ import annotations

from collections import defaultdict

from models import Connection, Zone


class ZoneGraph:
    """Manage zones and their bidirectional connections."""

    def __init__(self) -> None:
        """Initialize an empty zone graph."""
        self._zones: dict[str, Zone] = {}
        self._connections: dict[tuple[str, str], Connection] = {}
        self._adjacency: dict[str, set[str]] = defaultdict(set)

    @property
    def zones(self) -> dict[str, Zone]:
        """Expose zones indexed by name."""
        return self._zones

    @property
    def connections(self) -> tuple[Connection, ...]:
        """Expose the network links for presentation layers."""
        return tuple(self._connections.values())

    def add_zone(self, zone: Zone) -> None:
        """Register a uniquely named zone."""
        if zone.name in self._zones:
            raise ValueError(f"Duplicate zone: {zone.name}")
        self._zones[zone.name] = zone
        self._adjacency[zone.name]

    def add_connection(self, connection: Connection) -> None:
        """Register a bidirectional edge between existing zones."""
        if connection.first not in self._zones:
            raise ValueError(f"Unknown zone: {connection.first}")
        if connection.second not in self._zones:
            raise ValueError(f"Unknown zone: {connection.second}")
        key = (
            min(connection.first, connection.second),
            max(connection.first, connection.second),
        )
        if key in self._connections:
            raise ValueError("Duplicate connection")
        self._connections[key] = connection
        self._adjacency[connection.first].add(connection.second)
        self._adjacency[connection.second].add(connection.first)

    def neighbors(self, zone_name: str) -> tuple[str, ...]:
        """Return adjacent zone names."""
        if zone_name not in self._zones:
            raise KeyError(f"Unknown zone: {zone_name}")
        return tuple(sorted(self._adjacency[zone_name]))

    def get_connection(self, first: str, second: str) -> Connection:
        """Return the edge joining two zones."""
        key = (min(first, second), max(first, second))
        try:
            return self._connections[key]
        except KeyError as error:
            raise KeyError(f"No connection: {first}-{second}") from error
