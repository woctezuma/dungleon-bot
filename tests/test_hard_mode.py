import unittest

from dungleon_bot.feedback import ABSENT, CORRECT, CORRECT_PLUS, PRESENT, PRESENT_PLUS
from dungleon_bot.hard_mode import HardModeConstraints


class HardModeTests(unittest.TestCase):
    def test_fixed_required_and_banned_characters(self):
        history = [
            (
                "ABCDE",
                (CORRECT, PRESENT, ABSENT, PRESENT_PLUS, CORRECT_PLUS),
            )
        ]
        constraints = HardModeConstraints.from_history(history)
        self.assertTrue(constraints.allows("ABXDE"))
        self.assertFalse(constraints.allows("ABXDT"))
        self.assertFalse(constraints.allows("ABXDC"))
        self.assertFalse(constraints.allows("AXXDE"))

    def test_revealed_character_overrides_grey_for_duplicates(self):
        history = [("AAB", (ABSENT, CORRECT, ABSENT))]
        constraints = HardModeConstraints.from_history(history)
        self.assertTrue(constraints.allows("AAX"))
        self.assertFalse(constraints.allows("ABA"))

    def test_required_counts_use_maximum_not_sum(self):
        history = [("AA", (PRESENT, PRESENT)), ("AA", (PRESENT, PRESENT))]
        constraints = HardModeConstraints.from_history(history)
        self.assertEqual(constraints.required_counts, (("A", 2),))
        self.assertTrue(constraints.allows("AA"))
        self.assertFalse(constraints.allows("AB"))

    def test_contradictory_fixed_positions_are_rejected(self):
        history = [("AB", (CORRECT, ABSENT)), ("CB", (CORRECT, ABSENT))]
        with self.assertRaises(ValueError):
            HardModeConstraints.from_history(history)

    def test_invalid_history_is_rejected(self):
        with self.assertRaises(ValueError):
            HardModeConstraints.from_history([("AB", (CORRECT,))])
        with self.assertRaises(ValueError):
            HardModeConstraints.from_history([("AB", (CORRECT, 99))])


if __name__ == "__main__":
    unittest.main()
