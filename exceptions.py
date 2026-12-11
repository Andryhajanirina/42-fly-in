"""Application-specific exceptions."""


class MapParsingError(ValueError):
    """Signale une déclaration de carte invalide avec son numéro de ligne.

    Attributes:
        line_number: Numéro de ligne de la déclaration fautive, ou zéro
            lorsque l'erreur concerne le fichier dans son ensemble.
    """

    def __init__(self, line_number: int, message: str) -> None:
        """Construit une erreur de lecture contextualisée.

        Args:
            line_number: Numéro de ligne où l'erreur a été détectée.
            message: Explication de l'erreur de syntaxe ou de validation.
        """
        self.line_number = line_number
        super().__init__(f"Line {line_number}: {message}")


class SimulationError(RuntimeError):
    """Signale un état de simulation invalide ou bloqué.

    Cette exception est levée lorsque le moteur ne peut pas continuer
    conformément aux règles de déplacement.
    """
