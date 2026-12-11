"""Point d'entrée en ligne de commande de la simulation Fly-in."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from exceptions import MapParsingError, SimulationError
from map_parser import MapParser
from scheduler import TurnScheduler
from simulation import DroneSimulation
from visualizer import TerminalVisualizer


class FlyInApplication:
    """Configure et exécute l'application en mode terminal ou graphique."""

    def __init__(self) -> None:
        """Initialise les options acceptées par la ligne de commande."""
        self._parser = argparse.ArgumentParser(
            description=(
                "Simule le déplacement de drones dans un réseau de zones."
            ),
        )
        self._parser.add_argument(
            "map_file",
            type=Path,
            help="Chemin vers le fichier de carte à simuler.",
        )
        self._parser.add_argument(
            "--gui",
            action="store_true",
            help="Affiche la simulation animée dans une fenêtre Pygame.",
        )

    def _create_simulation(self, map_file: Path) -> DroneSimulation:
        """Charge une carte et construit une nouvelle simulation.

        Args:
            map_file: Chemin du fichier décrivant le réseau de zones.

        Returns:
            Une simulation initialisée avec la flotte et l'ordonnanceur.

        Raises:
            MapParsingError: Si le fichier est absent ou sa syntaxe invalide.
            SimulationError: Si aucun itinéraire exploitable ne peut être créé.
        """
        drone_count, graph, start, end = MapParser().parse_file(map_file)
        return DroneSimulation(
            graph, drone_count, start, end, TurnScheduler(graph)
        )

    def run(self, arguments: list[str] | None = None) -> int:
        """Exécute le mode demandé et renvoie le code de sortie.

        Args:
            arguments: Arguments CLI facultatifs. None utilise sys.argv.

        Returns:
            0 si l'exécution réussit, 1 si une erreur survient.
        """
        parsed = self._parser.parse_args(arguments)

        try:
            if parsed.gui:
                from pygame_visualizer import PygameVisualizer

                pygame_visualizer = PygameVisualizer()
                pygame_visualizer.run(
                    lambda: self._create_simulation(parsed.map_file)
                )
            else:
                simulation = self._create_simulation(parsed.map_file)
                terminal_visualizer = TerminalVisualizer()
                for turn_number, movements in enumerate(
                    simulation.run(), start=1
                ):
                    if movements:
                        print(
                            terminal_visualizer.render_turn(
                                turn_number, movements
                            )
                        )
        except (
            MapParsingError,
            SimulationError,
            ValueError,
            RuntimeError,
        ) as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1

        return 0


def main() -> int:
    """Démarre l'application.

    Returns:
        Le code de sortie de l'application.
    """
    return FlyInApplication().run()


if __name__ == "__main__":
    sys.exit(main())
