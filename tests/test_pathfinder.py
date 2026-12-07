"""Unit tests for candidate route search."""

import unittest

from graph import ZoneGraph
from models import Connection, Zone, ZoneType
from pathfinder import PathFinder


class PathFinderTests(unittest.TestCase):
    """Verify route costs, blocked zones, and priority tie-breaking."""

    def setUp(self) -> None:
        self.graph = ZoneGraph()

    def add_zone(
        self, name: str, zone_type: ZoneType = ZoneType.NORMAL
    ) -> None:
        self.graph.add_zone(
            Zone(name=name, x=0, y=0, zone_type=zone_type)
        )

    def connect(self, first: str, second: str) -> None:
        self.graph.add_connection(Connection(first, second))

    def test_finds_lowest_movement_cost_route(self) -> None:
        self.add_zone("start")
        self.add_zone("restricted", ZoneType.RESTRICTED)
        self.add_zone("detour")
        self.add_zone("end")
        self.connect("start", "restricted")
        self.connect("restricted", "end")
        self.connect("start", "detour")
        self.connect("detour", "end")

        route = PathFinder(self.graph).find_route("start", "end")

        self.assertEqual(route, ["start", "detour", "end"])

    def test_finds_multiple_distinct_routes_in_cost_order(self) -> None:
        self.add_zone("start")
        self.add_zone("left")
        self.add_zone("right")
        self.add_zone("end")
        self.connect("start", "left")
        self.connect("left", "end")
        self.connect("start", "right")
        self.connect("right", "end")

        routes = PathFinder(self.graph).find_routes(
            "start", "end", max_routes=2
        )

        self.assertEqual(
            routes,
            [
                ["start", "left", "end"],
                ["start", "right", "end"],
            ],
        )

    def test_avoids_blocked_zone(self) -> None:
        self.add_zone("start")
        self.add_zone("blocked", ZoneType.BLOCKED)
        self.add_zone("safe")
        self.add_zone("end")
        self.connect("start", "blocked")
        self.connect("blocked", "end")
        self.connect("start", "safe")
        self.connect("safe", "end")

        route = PathFinder(self.graph).find_route("start", "end")

        self.assertEqual(route, ["start", "safe", "end"])

    def test_prefers_priority_route_when_costs_are_equal(self) -> None:
        self.add_zone("start")
        self.add_zone("normal")
        self.add_zone("priority", ZoneType.PRIORITY)
        self.add_zone("end")
        self.connect("start", "normal")
        self.connect("normal", "end")
        self.connect("start", "priority")
        self.connect("priority", "end")

        route = PathFinder(self.graph).find_route("start", "end")

        self.assertEqual(route, ["start", "priority", "end"])

    def test_raises_when_no_route_exists(self) -> None:
        self.add_zone("start")
        self.add_zone("blocked", ZoneType.BLOCKED)
        self.add_zone("end")
        self.connect("start", "blocked")
        self.connect("blocked", "end")

        with self.assertRaisesRegex(ValueError, "No route"):
            PathFinder(self.graph).find_route("start", "end")

    def test_unknown_endpoint_is_rejected(self) -> None:
        self.add_zone("start")

        with self.assertRaisesRegex(ValueError, "Unknown end zone"):
            PathFinder(self.graph).find_route("start", "missing")


if __name__ == "__main__":
    unittest.main()
