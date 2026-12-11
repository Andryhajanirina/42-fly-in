"""Parser for Fly-in map files."""

from __future__ import annotations

import re
from pathlib import Path

from exceptions import MapParsingError
from graph import ZoneGraph
from models import Connection, Zone, ZoneType


_ZONE_PATTERN = re.compile(
    r"^(start_hub|hub|end_hub):\s+"
    r"(\S+)\s+(-?\d+)\s+(-?\d+)"
    r"(?:\s+\[(.*)\])?$"
)
_CONNECTION_PATTERN = re.compile(
    r"^connection:\s+(\S+)-(\S+)(?:\s+\[(.*)\])?$"
)
_ATTRIBUTE_PATTERN = re.compile(r"([a-z_]+)=([^\s]+)")


class MapParser:
    """Parse and validate the textual zone-network format."""

    def parse_file(self, file_path: Path) -> tuple[int, ZoneGraph, str, str]:
        """Read a map file and build its corresponding graph.

        Args:
            file_path: Path to the map file to parse.

        Returns:
            A tuple containing the drone count, graph, start-zone name,
            and end-zone name.

        Raises:
            MapParsingError: If the file cannot be read or contains a
                missing, invalid, or conflicting declaration.
        """
        try:
            lines = file_path.read_text(encoding="utf-8").splitlines()
        except OSError as error:
            message = f"Cannot read map file: {error}"
            raise MapParsingError(0, message) from error

        graph = ZoneGraph()
        drone_count: int | None = None
        start_name: str | None = None
        end_name: str | None = None

        for line_number, raw_line in enumerate(lines, start=1):
            line = raw_line.split("#", 1)[0].strip()
            if not line:
                continue

            if line.startswith("nb_drones:"):
                if drone_count is not None:
                    raise MapParsingError(
                        line_number, "Duplicate nb_drones declaration"
                    )
                value = line.partition(":")[2].strip()
                if not value.isdigit() or int(value) <= 0:
                    raise MapParsingError(
                        line_number, "nb_drones must be a positive integer"
                    )
                drone_count = int(value)
                continue

            zone_match = _ZONE_PATTERN.fullmatch(line)
            if zone_match is not None:
                declaration, name, x_value, y_value, raw_attributes = (
                    zone_match.groups()
                )
                if "-" in name:
                    raise MapParsingError(
                        line_number, "Zone names must not contain dashes"
                    )
                attributes = self._parse_attributes(
                    raw_attributes,
                    line_number,
                    {"color", "zone", "max_drones"},
                )
                zone_type_value = attributes.get("zone", "normal")
                try:
                    zone_type = ZoneType(zone_type_value)
                except ValueError as error:
                    allowed = ", ".join(item.value for item in ZoneType)
                    raise MapParsingError(
                        line_number,
                        f"Unknown zone type '{zone_type_value}' "
                        f"(expected one of: {allowed})",
                    ) from error

                max_drones = self._positive_integer(
                    attributes.get("max_drones", "1"),
                    "max_drones",
                    line_number,
                )
                is_start = declaration == "start_hub"
                is_end = declaration == "end_hub"

                if is_start:
                    if start_name is not None:
                        raise MapParsingError(
                            line_number, "Only one start_hub is allowed"
                        )
                    start_name = name
                if is_end:
                    if end_name is not None:
                        raise MapParsingError(
                            line_number, "Only one end_hub is allowed"
                        )
                    end_name = name

                try:
                    graph.add_zone(
                        Zone(
                            name=name,
                            x=int(x_value),
                            y=int(y_value),
                            zone_type=zone_type,
                            color=attributes.get("color"),
                            max_drones=max_drones,
                            is_start=is_start,
                            is_end=is_end,
                        )
                    )
                except ValueError as error:
                    raise MapParsingError(line_number, str(error)) from error
                continue

            connection_match = _CONNECTION_PATTERN.fullmatch(line)
            if connection_match is not None:
                first, second, raw_attributes = connection_match.groups()
                attributes = self._parse_attributes(
                    raw_attributes, line_number, {"max_link_capacity"}
                )
                capacity = self._positive_integer(
                    attributes.get("max_link_capacity", "1"),
                    "max_link_capacity",
                    line_number,
                )
                try:
                    graph.add_connection(
                        Connection(
                            first=first,
                            second=second,
                            max_link_capacity=capacity,
                        )
                    )
                except ValueError as error:
                    raise MapParsingError(line_number, str(error)) from error
                continue

            raise MapParsingError(line_number, "Unrecognized map declaration")

        if drone_count is None:
            raise MapParsingError(0, "Missing nb_drones declaration")
        if start_name is None:
            raise MapParsingError(0, "Missing start_hub declaration")
        if end_name is None:
            raise MapParsingError(0, "Missing end_hub declaration")

        return drone_count, graph, start_name, end_name

    def _parse_attributes(
        self,
        raw_attributes: str | None,
        line_number: int,
        allowed: set[str],
    ) -> dict[str, str]:
        """Parse the attributes declared inside brackets.

        Args:
            raw_attributes: Raw bracketed content, or None.
            line_number: Line number used in error messages.
            allowed: Set of permitted attribute names.

        Returns:
            Dictionary mapping each attribute name to its text value.

        Raises:
            MapParsingError: If the syntax is malformed, an attribute is
                unsupported, or an attribute is declared more than once.
        """
        if raw_attributes is None or not raw_attributes.strip():
            return {}

        attributes: dict[str, str] = {}
        position = 0
        for match in _ATTRIBUTE_PATTERN.finditer(raw_attributes):
            separator = raw_attributes[position:match.start()]
            if separator.strip():
                message = f"Malformed attribute syntax: {separator.strip()}"
                raise MapParsingError(line_number, message)
            key, value = match.groups()
            if key not in allowed:
                raise MapParsingError(
                    line_number, f"Unsupported attribute '{key}'"
                )
            if key in attributes:
                message = f"Duplicate attribute '{key}'"
                raise MapParsingError(line_number, message)
            attributes[key] = value
            position = match.end()

        if raw_attributes[position:].strip():
            remainder = raw_attributes[position:].strip()
            message = f"Malformed attribute syntax: {remainder}"
            raise MapParsingError(line_number, message)
        return attributes

    def _positive_integer(
        self, value: str, attribute: str, line_number: int
    ) -> int:
        """Convert an attribute value to a strictly positive integer.

        Args:
            value: Text value to convert.
            attribute: Attribute name used in the error message.
            line_number: Line number of the declaration.

        Returns:
            The converted capacity value.

        Raises:
            MapParsingError: If the value is not a positive integer.
        """
        if not value.isdigit() or int(value) <= 0:
            message = f"{attribute} must be a positive integer"
            raise MapParsingError(line_number, message)
        return int(value)
