import unittest

from dungleon_bot.feedback import (
    ABSENT,
    CORRECT,
    CORRECT_PLUS,
    PRESENT,
    PRESENT_PLUS,
    consistent_with_history,
    feedback,
    feedback_code,
    format_feedback,
    is_solved,
    parse_feedback,
    states_to_code,
)


class FeedbackTests(unittest.TestCase):
    def test_exact_match_has_no_plus(self):
        self.assertEqual(
            feedback("WBBCC", "WBBCC"),
            (CORRECT, CORRECT, CORRECT, CORRECT, CORRECT),
        )

    def test_present_absent_and_correct(self):
        self.assertEqual(
            feedback("CMFCS", "WCSCS"),
            (PRESENT, ABSENT, ABSENT, CORRECT, CORRECT_PLUS),
        )

    def test_plus_marks_all_matching_copies(self):
        self.assertEqual(
            feedback("CMFCS", "WCCCS"),
            (PRESENT_PLUS, ABSENT, ABSENT, CORRECT_PLUS, CORRECT),
        )

    def test_extra_copy_to_the_right_marks_green(self):
        self.assertEqual(
            feedback("AWSCW", "VWSCS"),
            (ABSENT, CORRECT, CORRECT_PLUS, CORRECT, ABSENT),
        )

    def test_repeated_green_tiles_are_all_plus(self):
        self.assertEqual(
            feedback("SSCCW", "SSCCS"),
            (CORRECT_PLUS, CORRECT_PLUS, CORRECT, CORRECT, ABSENT),
        )

    def test_duplicate_guess_uses_available_copies(self):
        self.assertEqual(
            feedback("BAA", "ABB"),
            (PRESENT_PLUS, PRESENT, ABSENT),
        )

    def test_grey_tile_never_gets_plus(self):
        self.assertEqual(
            feedback("AAAAA", "ABBBB"),
            (CORRECT, ABSENT, ABSENT, ABSENT, ABSENT),
        )

    def test_plus_can_be_collapsed_to_legacy_feedback(self):
        guess = "CMFCS"
        solutions = ("WCCCS", "WCSCS")
        with_plus = [feedback_code(guess, solution, True) for solution in solutions]
        without_plus = [
            feedback_code(guess, solution, False) for solution in solutions
        ]
        self.assertNotEqual(with_plus[0], with_plus[1])
        self.assertEqual(without_plus[0], without_plus[1])
        states = feedback(guess, solutions[0], True)
        self.assertEqual(
            states_to_code(states, False),
            feedback_code(guess, solutions[0], False),
        )

    def test_history_filter_uses_plus(self):
        history = [("CMFCS", feedback("CMFCS", "WCCCS"))]
        self.assertTrue(consistent_with_history("WCCCS", history))
        self.assertFalse(consistent_with_history("WCSCS", history))

    def test_format_and_parse_round_trip(self):
        states = (ABSENT, PRESENT, CORRECT, PRESENT_PLUS, CORRECT_PLUS)
        self.assertEqual(format_feedback(states), "xygYG")
        self.assertEqual(parse_feedback("xygYG"), states)

    def test_solved_detection(self):
        self.assertTrue(is_solved((CORRECT, CORRECT)))
        self.assertTrue(is_solved((CORRECT_PLUS, CORRECT_PLUS)))
        self.assertFalse(is_solved((CORRECT, PRESENT)))
        self.assertFalse(is_solved(()))

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            feedback("ABC", "AB")
        with self.assertRaises(ValueError):
            parse_feedback("xyz")
        with self.assertRaises(ValueError):
            format_feedback((-1,))


if __name__ == "__main__":
    unittest.main()
