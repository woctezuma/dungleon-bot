import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from dungleon_bot.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.data_dir = Path(__file__).resolve().parents[1] / "data"

    def run_cli(self, *arguments):
        output = io.StringIO()
        with redirect_stdout(output):
            main(list(arguments))
        return output.getvalue()

    def test_validate_data(self):
        result = json.loads(
            self.run_cli("validate-data", "--data-dir", str(self.data_dir))
        )
        self.assertEqual(result["counts"]["solutions"], 3268)

    def test_rank(self):
        result = json.loads(
            self.run_cli(
                "rank",
                "--data-dir",
                str(self.data_dir),
                "--guess-limit",
                "2",
                "--solution-limit",
                "8",
                "--top",
                "1",
            )
        )
        self.assertEqual(len(result["results"]), 1)
        self.assertEqual(result["results"][0]["rank"], 1)

    def test_evaluate(self):
        result = json.loads(
            self.run_cli(
                "evaluate",
                "--data-dir",
                str(self.data_dir),
                "--guess-limit",
                "4",
                "--solution-limit",
                "2",
                "--max-turns",
                "2",
                "--hard-mode",
            )
        )
        self.assertEqual(result["metrics"]["solutions_evaluated"], 2)
        self.assertTrue(result["settings"]["hard_mode"])

    def test_benchmark(self):
        result = json.loads(
            self.run_cli(
                "benchmark",
                "--data-dir",
                str(self.data_dir),
                "--guess-limit",
                "2",
                "--solution-limit",
                "8",
            )
        )
        self.assertEqual(result["algorithm"], "complex")
        self.assertGreater(result["speedup"], 0)

    def test_generate(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "metadata.json"
            self.run_cli(
                "generate",
                "--data-dir",
                str(self.data_dir),
                "--guess-limit",
                "2",
                "--solution-limit",
                "8",
                "--output-dir",
                directory,
                "--output",
                str(output),
            )
            self.assertTrue(output.exists())
            self.assertTrue((Path(directory) / "summary.md").exists())


if __name__ == "__main__":
    unittest.main()
