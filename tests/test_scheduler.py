"""Unit tests for conflict-aware turn scheduling."""

import unittest

from graph import ZoneGraph
from models import Connection, Drone, Zone, ZoneType
from scheduler import TurnScheduler


class TurnSchedulerTests(unittest.TestCase):
    """Verify zone, link, and restricted-transit scheduling rules."""

    def setUp(self) -> None:
        self.graph = ZoneGraph()
        self.scheduler = TurnScheduler(self.graph)

    def add_zone(
        self,
        name: str,
        zone_type: ZoneType = ZoneType.NORMAL,
        max_drones: int = 1,
        is_start: bool = False,
        is_end: bool = False,
    ) -> None:
        self.graph.add_zone(
            Zone(
                name=name,
                x=0,
                y=0,
                zone_type=zone_type,
                max_drones=max_drones,
                is_start=is_start,
                is_end=is_end,
            )
        )

    def connect(
        self, first: str, second: str, capacity: int = 1
    ) -> None:
        self.graph.add_connection(
            Connection(first, second, max_link_capacity=capacity)
        )

    def test_moves_drone_to_available_normal_zone(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("end", is_end=True)
        self.connect("start", "end")
        drone = Drone(1, "start")
        self.graph.zones["start"].occupants.add(1)

        movements = self.scheduler.schedule_turn(
            [drone], {1: ["start", "end"]}
        )

        self.assertEqual(movements, ["D1-end"])
        self.assertEqual(drone.current_zone, "end")
        self.assertTrue(drone.delivered)
        self.assertIn(1, self.graph.zones["end"].occupants)
        self.assertNotIn(1, self.graph.zones["start"].occupants)

    def test_zone_capacity_blocks_additional_arrival(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("target", max_drones=1)
        self.add_zone("end", is_end=True)
        self.connect("start", "target")
        first = Drone(1, "target")
        second = Drone(2, "start")
        self.graph.zones["target"].occupants.add(1)
        self.graph.zones["start"].occupants.add(2)

        movements = self.scheduler.schedule_turn(
            [first, second], {1: ["target"], 2: ["start", "target"]}
        )

        self.assertEqual(movements, [])
        self.assertEqual(second.current_zone, "start")

    def test_departure_frees_capacity_for_same_turn_arrival(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("middle", max_drones=1)
        self.add_zone("end", is_end=True)
        self.connect("start", "middle")
        self.connect("middle", "end")
        leaving = Drone(1, "middle")
        arriving = Drone(2, "start")
        self.graph.zones["middle"].occupants.add(1)
        self.graph.zones["start"].occupants.add(2)

        movements = self.scheduler.schedule_turn(
            [leaving, arriving],
            {1: ["middle", "end"], 2: ["start", "middle", "end"]},
        )

        self.assertEqual(set(movements), {"D1-end", "D2-middle"})
        self.assertEqual(self.graph.zones["middle"].occupants, {2})

    def test_retries_arrival_after_same_turn_departure(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("middle", max_drones=1)
        self.add_zone("end", is_end=True)
        for name in ("side1", "side2", "side3"):
            self.add_zone(name)
            self.connect(name, "start")
        self.connect("start", "middle")
        self.connect("middle", "end")

        leaving = Drone(1, "middle")
        first_arrival = Drone(2, "start")
        second_arrival = Drone(3, "start")
        waiting = [
            Drone(4, "side1"),
            Drone(5, "side2"),
            Drone(6, "side3"),
        ]
        self.graph.zones["middle"].occupants.add(1)
        self.graph.zones["start"].occupants.update({2, 3})
        for drone in waiting:
            self.graph.zones[drone.current_zone].occupants.add(
                drone.drone_id
            )

        routes = {
            1: ["middle", "end"],
            2: ["start", "middle", "end"],
            3: ["start", "middle", "end"],
            4: ["side1", "start", "middle", "end"],
            5: ["side2", "start", "middle", "end"],
            6: ["side3", "start", "middle", "end"],
        }
        movements = self.scheduler.schedule_turn(
            [leaving, first_arrival, second_arrival, *waiting],
            routes,
        )

        self.assertIn("D1-end", movements)
        self.assertEqual(self.graph.zones["middle"].occupants, {2})
        self.assertEqual(first_arrival.current_zone, "middle")
        self.assertEqual(second_arrival.current_zone, "start")

    def test_restricted_zone_requires_two_turns(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("restricted", ZoneType.RESTRICTED)
        self.add_zone("end", is_end=True)
        self.connect("start", "restricted")
        self.connect("restricted", "end")
        drone = Drone(1, "start")
        self.graph.zones["start"].occupants.add(1)
        route = {1: ["start", "restricted", "end"]}

        first_turn = self.scheduler.schedule_turn([drone], route)
        self.assertEqual(len(first_turn), 1)
        self.assertEqual(drone.transit_destination, "restricted")
        self.assertNotIn(1, self.graph.zones["restricted"].occupants)

        second_turn = self.scheduler.schedule_turn([drone], route)
        self.assertEqual(second_turn, ["D1-restricted"])
        self.assertEqual(drone.current_zone, "restricted")
        self.assertIsNone(drone.transit_connection)
        self.assertIn(1, self.graph.zones["restricted"].occupants)

        third_turn = self.scheduler.schedule_turn([drone], route)
        self.assertEqual(third_turn, ["D1-end"])
        self.assertTrue(drone.delivered)

    def test_connection_capacity_limits_simultaneous_crossings(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("end", is_end=True)
        self.connect("start", "end", capacity=1)
        first = Drone(1, "start")
        second = Drone(2, "start")
        self.graph.zones["start"].occupants.update({1, 2})

        movements = self.scheduler.schedule_turn(
            [first, second],
            {1: ["start", "end"], 2: ["start", "end"]},
        )

        self.assertEqual(movements, ["D1-end"])
        self.assertEqual(first.current_zone, "end")
        self.assertEqual(second.current_zone, "start")


if __name__ == "__main__":
    unittest.main()
