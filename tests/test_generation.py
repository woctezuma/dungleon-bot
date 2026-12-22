import tempfile
import unittest
from pathlib import Path

from dungleon_bot.data import DataSet
from dungleon_bot.generation import generate_results


class GenerationTests(unittest.TestCase):
    def setUp(self):
        words = ("ABCD", "ABCE", "ABDE", "ACDE")
        self.data = DataSet(
            guesses=words,
            solutions=words,
            seen_solutions=words[:2],
            hashes={"guesses": "abc123", "solutions": "def456", "seen_solutions": "ghi789"},
            snapshot={"seen_solutions": {"date": "2023-09-04"}},
        )

    def test_generation_is_byte_for_byte_reproducible(self):
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            first_metadata = generate_results(self.data, first, 0, 0, seed=4)
            second_metadata = generate_results(self.data, second, 0, 0, seed=4)
            self.assertEqual(first_metadata, second_metadata)
            first_files = sorted(path.name for path in Path(first).iterdir())
            second_files = sorted(path.name for path in Path(second).iterdir())
            self.assertEqual(first_files, second_files)
            for name in first_files:
                self.assertEqual(
                    (Path(first) / name).read_bytes(),
                    (Path(second) / name).read_bytes(),
                    name,
                )

    def test_generation_writes_all_algorithms_and_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            metadata = generate_results(self.data, directory, 0, 0)
            root = Path(directory)
            self.assertEqual(len(metadata["best_guesses"]), 8)
            self.assertEqual(
                {row["algorithm"] for row in metadata["best_guesses"]},
                {"simple", "complex", "minmax", "maxentropy"},
            )
            csv_text = (root / "constrained-scores.csv").read_text()
            self.assertIn("simple_rank,complex_rank,minmax_rank,maxentropy_rank", csv_text)
            self.assertIn("# Dungleon Bot results", (root / "summary.md").read_text())
            self.assertTrue((root / "metadata.json").exists())


if __name__ == "__main__":
    unittest.main()
