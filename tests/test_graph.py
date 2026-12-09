"""Unit tests for the zone graph presentation interface."""

import unittest

from graph import ZoneGraph
from models import Connection, Zone


class ZoneGraphTests(unittest.TestCase):
    """Verify graph accessors and connection registration."""

    def test_connections_exposes_registered_links(self) -> None:
        graph = ZoneGraph()
        graph.add_zone(Zone("start", 0, 0, is_start=True))
        graph.add_zone(Zone("end", 1, 0, is_end=True))
        connection = Connection("start", "end", max_link_capacity=3)

        graph.add_connection(connection)

        self.assertEqual(graph.connections, (connection,))
        self.assertEqual(graph.get_connection("start", "end"), connection)


if __name__ == "__main__":
    unittest.main()
