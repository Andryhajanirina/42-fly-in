"""Typed domain objects for the Fly-in simulation."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ZoneType(Enum):
    """Zone types supported by the assignment."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


@dataclass
class Zone:
    """A zone in the drone network."""

    name: str
    x: int
    y: int
    zone_type: ZoneType = ZoneType.NORMAL
    color: str | None = None
    max_drones: int = 1
    is_start: bool = False
    is_end: bool = False
    occupants: set[int] = field(default_factory=set)

    @property
    def movement_cost(self) -> int:
        """Return the entry cost in simulation turns."""
        return 2 if self.zone_type is ZoneType.RESTRICTED else 1

    def has_capacity_for(self, incoming: int = 1) -> bool:
        """Indique si la zone peut accueillir des drones supplémentaires.

        Args:
            incoming: Nombre de drones qui souhaitent entrer dans la zone.

        Returns:
            True si la capacité suffit, ou si la zone est le départ
            ou l'arrivée.
        """
        return self.is_start or self.is_end or (
            len(self.occupants) + incoming <= self.max_drones
        )


@dataclass
class Connection:
    """A bidirectional connection between two zones."""

    first: str
    second: str
    max_link_capacity: int = 1

    @property
    def name(self) -> str:
        """Return the connection display name."""
        return f"{self.first}-{self.second}"


@dataclass
class Drone:
    """A drone with a stable identifier and transit state."""

    drone_id: int
    current_zone: str
    delivered: bool = False
    transit_connection: str | None = None
    transit_destination: str | None = None
    transit_remaining: int = 0

    @property
    def label(self) -> str:
        """Return the identifier used in movement output."""
        return f"D{self.drone_id}"
