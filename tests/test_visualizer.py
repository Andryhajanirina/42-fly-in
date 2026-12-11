"""Tests de la mise en forme des sorties du terminal."""

from __future__ import annotations

import unittest

from models import Zone
from visualizer import TerminalVisualizer


class TerminalVisualizerTests(unittest.TestCase):
    """Vérifie les modes coloré et non coloré du visualiseur."""

    def test_plain_output_contains_no_ansi_sequences(self) -> None:
        """La sortie sans couleurs reste adaptée aux scripts."""
        visualizer = TerminalVisualizer(use_color=False)

        rendered = visualizer.render_turn(
            3, ["D1-middle", "D2-gate_a-gate_b"]
        )

        self.assertEqual(rendered, "D1-middle D2-gate_a-gate_b")
        self.assertNotIn("\033[", rendered)

    def test_colored_output_distinguishes_drones_and_destinations(self) -> None:
        """Les drones, zones et traversées restreintes ont des couleurs."""
        visualizer = TerminalVisualizer(use_color=True)

        rendered = visualizer.render_turn(
            3, ["D1-middle", "D2-gate_a-gate_b"]
        )

        self.assertIn("Tour 03", rendered)
        self.assertIn("\033[1;36mD1\033[0m", rendered)
        self.assertIn("\033[32mmiddle\033[0m", rendered)
        self.assertIn("\033[33mgate_a-gate_b\033[0m", rendered)

    def test_zone_label_can_be_rendered_without_colors(self) -> None:
        """Le nom et les coordonnées restent lisibles sans ANSI."""
        visualizer = TerminalVisualizer(use_color=False)
        zone = Zone(name="middle", x=4, y=2)

        self.assertEqual(visualizer.render_zone(zone), "middle (4, 2)")


if __name__ == "__main__":
    unittest.main()
