"""Command-line integration tests for Fly-in."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from main import FlyInApplication


class FlyInApplicationTests(unittest.TestCase):
    """Verify CLI output and error handling."""

    def test_runs_map_and_prints_only_turn_movements(self) -> None:
        source = (
            "nb_drones: 2\n"
            "start_hub: start 0 0\n"
            "hub: middle 1 0\n"
            "end_hub: finish 2 0\n"
            "connection: start-middle\n"
            "connection: middle-finish\n"
        )
        with TemporaryDirectory() as directory:
            map_path = Path(directory) / "valid_map.txt"
            map_path.write_text(source, encoding="utf-8")
            output = StringIO()
            errors = StringIO()

            with redirect_stdout(output), redirect_stderr(errors):
                status = FlyInApplication().run([str(map_path)])

        self.assertEqual(status, 0)
        self.assertEqual(
            output.getvalue(),
            "D1-middle\n"
            "D1-finish D2-middle\n"
            "D2-finish\n",
        )
        self.assertEqual(errors.getvalue(), "")

    def test_invalid_map_reports_error_without_simulation_output(self) -> None:
        source = "nb_drones: 1\nstart_hub: start 0 0\n"
        with TemporaryDirectory() as directory:
            map_path = Path(directory) / "invalid_map.txt"
            map_path.write_text(source, encoding="utf-8")
            output = StringIO()
            errors = StringIO()

            with redirect_stdout(output), redirect_stderr(errors):
                status = FlyInApplication().run([str(map_path)])

        self.assertEqual(status, 1)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("Error:", errors.getvalue())
        self.assertIn("Missing end_hub", errors.getvalue())


if __name__ == "__main__":
    unittest.main()
