"""Unit tests for parsing Fly-in maps."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from exceptions import MapParsingError
from map_parser import MapParser
from models import ZoneType


ROOT = Path(__file__).resolve().parents[1]
MAP_FILES = sorted((ROOT / "maps").glob("*/*.txt"))


class MapParserTests(unittest.TestCase):
    """Verify real maps and core parser validation rules."""

    def setUp(self) -> None:
        self.parser = MapParser()

    def test_all_supplied_maps_parse(self) -> None:
        """Every supplied challenge map should produce a valid graph."""
        self.assertEqual(len(MAP_FILES), 10)

        for map_file in MAP_FILES:
            with self.subTest(map_file=map_file.name):
                drone_count, graph, start_name, end_name = (
                    self.parser.parse_file(map_file)
                )

                self.assertGreater(drone_count, 0)
                self.assertIn(start_name, graph.zones)
                self.assertIn(end_name, graph.zones)
                self.assertTrue(graph.zones[start_name].is_start)
                self.assertTrue(graph.zones[end_name].is_end)
                self.assertGreater(len(graph.zones), 1)

    def test_zone_and_connection_attributes_are_parsed(self) -> None:
        """Zone types and capacities should retain their declared values."""
        source = (
            "nb_drones: 3\n"
            "start_hub: start -1 0\n"
            "hub: slow 0 0 [zone=restricted max_drones=2 color=blue]\n"
            "hub: fast 0 1 [zone=priority max_drones=4]\n"
            "end_hub: finish 1 0\n"
            "connection: start-slow [max_link_capacity=3]\n"
            "connection: slow-finish\n"
            "connection: start-fast\n"
            "connection: fast-finish\n"
        )

        with TemporaryDirectory() as directory:
            map_path = Path(directory) / "attributes.txt"
            map_path.write_text(source, encoding="utf-8")
            drone_count, graph, start_name, end_name = (
                self.parser.parse_file(map_path)
            )

        self.assertEqual(drone_count, 3)
        self.assertEqual((start_name, end_name), ("start", "finish"))
        self.assertEqual(
            graph.zones["slow"].zone_type, ZoneType.RESTRICTED
        )
        self.assertEqual(graph.zones["slow"].movement_cost, 2)
        self.assertEqual(graph.zones["slow"].max_drones, 2)
        self.assertEqual(
            graph.zones["fast"].zone_type, ZoneType.PRIORITY
        )
        start_slow = graph.get_connection("start", "slow")
        self.assertEqual(start_slow.max_link_capacity, 3)
        slow_finish = graph.get_connection("slow", "finish")
        self.assertEqual(slow_finish.max_link_capacity, 1)

    def test_unknown_zone_type_is_rejected(self) -> None:
        """Unknown zone types should report the source line."""
        source = (
            "nb_drones: 1\n"
            "start_hub: start 0 0\n"
            "hub: middle 1 0 [zone=teleport]\n"
            "end_hub: finish 2 0\n"
            "connection: start-middle\n"
            "connection: middle-finish\n"
        )

        with TemporaryDirectory() as directory:
            map_path = Path(directory) / "invalid.txt"
            map_path.write_text(source, encoding="utf-8")
            with self.assertRaises(MapParsingError) as context:
                self.parser.parse_file(map_path)

        self.assertIn("Line 3:", str(context.exception))

    def test_missing_connection_endpoint_is_rejected(self) -> None:
        """Connections may only reference zones already declared."""
        source = (
            "nb_drones: 1\n"
            "start_hub: start 0 0\n"
            "end_hub: finish 1 0\n"
            "connection: start-unknown\n"
        )

        with TemporaryDirectory() as directory:
            map_path = Path(directory) / "invalid.txt"
            map_path.write_text(source, encoding="utf-8")
            with self.assertRaises(MapParsingError):
                self.parser.parse_file(map_path)


if __name__ == "__main__":
    unittest.main()
