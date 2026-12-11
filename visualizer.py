"""Mise en forme des informations de simulation dans le terminal."""

from __future__ import annotations

import os
import sys

from models import Zone


class TerminalVisualizer:
    """Formate les zones et les déplacements pour une sortie lisible."""

    _RESET = "\033[0m"
    _BOLD_CYAN = "\033[1;36m"
    _GREEN = "\033[32m"
    _YELLOW = "\033[33m"
    _CYAN = "\033[36m"

    def __init__(self, use_color: bool | None = None) -> None:
        """Configure l'utilisation des couleurs ANSI.

        Args:
            use_color: Force l'activation ou la désactivation des couleurs.
                Si la valeur est None, les couleurs sont activées uniquement
                lorsque la sortie standard est un terminal et que NO_COLOR
                n'est pas défini dans l'environnement.
        """
        if use_color is None:
            self._use_color = (
                sys.stdout.isatty() and "NO_COLOR" not in os.environ
            )
        else:
            self._use_color = use_color

    def render_zone(self, zone: Zone) -> str:
        """Formate le nom et les coordonnées d'une zone.

        Args:
            zone: Zone du réseau à représenter.

        Returns:
            Nom et coordonnées de la zone, éventuellement colorés.
        """
        label = f"{zone.name} ({zone.x}, {zone.y})"
        if not self._use_color:
            return label
        return f"{self._CYAN}{label}{self._RESET}"

    def render_turn(self, turn_number: int, movements: list[str]) -> str:
        """Formate les déplacements effectués pendant un tour.

        Les identifiants des drones sont affichés en cyan, les destinations
        ordinaires en vert et les traversées de connexions restreintes en
        jaune. Le texte reste strictement dépourvu de codes ANSI lorsque les
        couleurs sont désactivées, afin de préserver les sorties scriptables.

        Args:
            turn_number: Numéro du tour qui vient de se terminer.
            movements: Déplacements produits par l'ordonnanceur.

        Returns:
            Une ligne contenant les déplacements du tour.
        """
        if not self._use_color:
            return " ".join(movements)

        colored = []
        for movement in movements:
            drone, separator, destination = movement.partition("-")
            if not separator:
                colored.append(movement)
                continue

            color = self._YELLOW if "-" in destination else self._GREEN
            colored.append(
                f"{self._BOLD_CYAN}{drone}{self._RESET}-"
                f"{color}{destination}{self._RESET}"
            )

        heading = f"{self._BOLD_CYAN}Tour {turn_number:02d}{self._RESET}"
        return f"{heading}  " + "  ".join(colored)
