"""Unit tests for the complete drone simulation."""

import unittest

from exceptions import SimulationError
from graph import ZoneGraph
from models import Connection, Zone, ZoneType
from scheduler import TurnScheduler
from simulation import DroneSimulation


class DroneSimulationTests(unittest.TestCase):
    """Verify fleet initialization, turn progression, and deadlock handling."""

    def setUp(self) -> None:
        self.graph = ZoneGraph()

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

    def connect(self, first: str, second: str, capacity: int = 1) -> None:
        self.graph.add_connection(
            Connection(first, second, max_link_capacity=capacity)
        )

    def make_simulation(
        self, drone_count: int, start: str = "start", end: str = "end"
    ) -> DroneSimulation:
        return DroneSimulation(
            self.graph,
            drone_count,
            start,
            end,
            TurnScheduler(self.graph),
        )

    def test_delivers_multiple_drones_through_a_linear_route(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("middle")
        self.add_zone("end", is_end=True)
        self.connect("start", "middle")
        self.connect("middle", "end")

        simulation = self.make_simulation(2)

        self.assertEqual(
            simulation.run(),
            [
                ["D1-middle"],
                ["D1-end", "D2-middle"],
                ["D2-end"],
            ],
        )
        self.assertTrue(all(drone.delivered for drone in simulation.drones))

    def test_step_advances_exactly_one_turn(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("middle")
        self.add_zone("end", is_end=True)
        self.connect("start", "middle")
        self.connect("middle", "end")

        simulation = self.make_simulation(1)

        self.assertFalse(simulation.is_complete)
        self.assertEqual(simulation.turn_count, 0)
        self.assertEqual(simulation.step(), ["D1-middle"])
        self.assertEqual(simulation.turn_count, 1)
        self.assertEqual(simulation.drones[0].current_zone, "middle")
        self.assertFalse(simulation.is_complete)

        self.assertEqual(simulation.step(), ["D1-end"])
        self.assertEqual(simulation.turn_count, 2)
        self.assertTrue(simulation.is_complete)

    def test_assignment_evaluation_uses_the_real_scheduler(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("middle")
        self.add_zone("end", is_end=True)
        self.connect("start", "middle")
        self.connect("middle", "end")

        simulation = self.make_simulation(2)
        assignments = {
            1: ["start", "middle", "end"],
            2: ["start", "middle", "end"],
        }

        self.assertEqual(
            simulation._evaluate_assignment(assignments),
            (3, 5),
        )
        self.assertEqual(
            simulation.graph.zones["start"].occupants,
            {1, 2},
        )

    def test_step_after_completion_does_not_advance_turn_count(self) -> None:
        self.add_zone("start", is_start=True, is_end=True)

        simulation = self.make_simulation(1, start="start", end="start")

        self.assertTrue(simulation.is_complete)
        self.assertEqual(simulation.step(), [])
        self.assertEqual(simulation.turn_count, 0)

    def test_distributes_drones_across_parallel_routes(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("left")
        self.add_zone("right")
        self.add_zone("end", is_end=True)
        self.connect("start", "left")
        self.connect("left", "end")
        self.connect("start", "right")
        self.connect("right", "end")

        simulation = self.make_simulation(2)

        self.assertEqual(
            simulation.run(),
            [
                ["D1-left", "D2-right"],
                ["D1-end", "D2-end"],
            ],
        )

    def test_uses_priority_bypasses_under_shared_bottleneck_load(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("gate1")
        self.add_zone("gate2")
        self.add_zone("gate3")
        self.add_zone("waiting_area1", max_drones=4)
        self.add_zone("waiting_area2", max_drones=4)
        self.add_zone("waiting_area3", max_drones=4)
        self.add_zone(
            "restricted_tunnel1", ZoneType.RESTRICTED, max_drones=2
        )
        self.add_zone(
            "restricted_tunnel2", ZoneType.RESTRICTED, max_drones=2
        )
        self.add_zone(
            "restricted_tunnel3", ZoneType.RESTRICTED, max_drones=2
        )
        self.add_zone(
            "priority_bypass1", ZoneType.PRIORITY, max_drones=3
        )
        self.add_zone(
            "priority_bypass2", ZoneType.PRIORITY, max_drones=3
        )
        self.add_zone("convergence", max_drones=6)
        self.add_zone("final_bottleneck", max_drones=3)
        self.add_zone("goal", is_end=True)

        self.connect("start", "gate1")
        self.connect("start", "gate2")
        self.connect("start", "gate3")
        self.connect("gate1", "gate2")
        self.connect("gate2", "gate3")
        self.connect("gate1", "waiting_area1")
        self.connect("gate2", "waiting_area2")
        self.connect("gate3", "waiting_area3")
        self.connect("waiting_area1", "waiting_area2")
        self.connect("waiting_area2", "waiting_area3")
        self.connect("gate3", "restricted_tunnel1")
        self.connect("restricted_tunnel1", "restricted_tunnel2")
        self.connect("restricted_tunnel2", "restricted_tunnel3")
        self.connect("restricted_tunnel3", "convergence")
        self.connect("waiting_area1", "priority_bypass1")
        self.connect("waiting_area2", "priority_bypass2")
        self.connect("priority_bypass1", "priority_bypass2")
        self.connect("priority_bypass2", "convergence", capacity=2)
        self.connect("convergence", "final_bottleneck", capacity=3)
        self.connect("final_bottleneck", "goal")
        self.connect("waiting_area3", "convergence")

        simulation = self.make_simulation(12, end="goal")
        turns = simulation.run()
        movements = [
            movement for turn in turns for movement in turn
        ]

        visited_zones = {
            movement.rsplit("-", 1)[-1] for movement in movements
        }
        self.assertIn("priority_bypass1", visited_zones)
        self.assertIn("priority_bypass2", visited_zones)
        self.assertTrue(simulation.is_complete)

    def test_restricted_zone_uses_two_turns(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("restricted", ZoneType.RESTRICTED)
        self.add_zone("end", is_end=True)
        self.connect("start", "restricted")
        self.connect("restricted", "end")

        simulation = self.make_simulation(1)

        self.assertEqual(
            simulation.run(),
            [
                ["D1-start-restricted"],
                ["D1-restricted"],
                ["D1-end"],
            ],
        )

    def test_raises_when_no_route_exists(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("blocked", ZoneType.BLOCKED)
        self.add_zone("end", is_end=True)
        self.connect("start", "blocked")
        self.connect("blocked", "end")

        with self.assertRaisesRegex(SimulationError, "No route"):
            self.make_simulation(1)

    def test_raises_when_scheduler_cannot_make_progress(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("occupied")
        self.add_zone("end", is_end=True)
        self.connect("start", "occupied")
        self.connect("occupied", "end")
        self.graph.zones["occupied"].occupants.add(99)

        simulation = self.make_simulation(1)

        with self.assertRaisesRegex(SimulationError, "Simulation stalled"):
            simulation.run()

    def test_start_equal_to_end_delivers_without_turns(self) -> None:
        self.add_zone("start", is_start=True, is_end=True)

        simulation = self.make_simulation(2, start="start", end="start")

        self.assertEqual(simulation.run(), [])
        self.assertTrue(all(drone.delivered for drone in simulation.drones))

    def test_rejects_non_positive_drone_count(self) -> None:
        self.add_zone("start", is_start=True)
        self.add_zone("end", is_end=True)
        self.connect("start", "end")

        with self.assertRaisesRegex(ValueError, "positive integer"):
            self.make_simulation(0)


if __name__ == "__main__":
    unittest.main()
