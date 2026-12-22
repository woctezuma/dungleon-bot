import tempfile
import unittest
from pathlib import Path

from dungleon_bot.data import data_report, load_data


class DataTests(unittest.TestCase):
    def test_repository_data(self):
        root = Path(__file__).resolve().parents[1] / "data"
        report = data_report(load_data(root))
        self.assertEqual(
            report["counts"],
            {"guesses": 20258, "solutions": 3268, "seen_solutions": 394},
        )
        self.assertEqual(report["word_length"], 5)
        self.assertEqual(report["snapshot"]["seen_solutions"]["through_dungleon"], 576)
        self.assertTrue(all(len(digest) == 64 for digest in report["sha256"].values()))

    def test_duplicate_words_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "dungleon_guesses.txt").write_text("AB\nAB\n")
            (root / "dungleon_solutions.txt").write_text("AB\n")
            (root / "dungleon_solutions.seen.txt").write_text("AB\n")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                load_data(root)

    def test_seen_solutions_must_be_in_solution_list(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "dungleon_guesses.txt").write_text("AB\nCD\n")
            (root / "dungleon_solutions.txt").write_text("AB\n")
            (root / "dungleon_solutions.seen.txt").write_text("CD\n")
            with self.assertRaisesRegex(ValueError, "seen solution"):
                load_data(root)


if __name__ == "__main__":
    unittest.main()
