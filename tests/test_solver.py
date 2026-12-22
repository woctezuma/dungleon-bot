import unittest

from dungleon_bot.benchmark import naive_complex_score
from dungleon_bot.feedback import feedback
from dungleon_bot.hard_mode import HardModeConstraints
from dungleon_bot.solver import (
    ALGORITHMS,
    Solver,
    evaluate,
    rank_guesses,
    sample_items,
    score_guess,
)


class SolverTests(unittest.TestCase):
    def setUp(self):
        self.guesses = ("ABCD", "ABCE", "ABDE", "ACDE", "BCDE", "AAAA")
        self.solutions = ("ABCD", "ABCE", "ABDE", "ACDE")

    def test_complex_score_matches_naive_rescan(self):
        for guess in self.guesses:
            optimized = score_guess(guess, self.solutions).expected_remaining
            naive = naive_complex_score(guess, self.solutions)
            self.assertAlmostEqual(optimized, naive)

    def test_all_algorithms_have_deterministic_ranks(self):
        for algorithm in ALGORITHMS:
            first = rank_guesses(self.guesses, self.solutions, algorithm)
            second = rank_guesses(self.guesses, self.solutions, algorithm)
            self.assertEqual(first, second)
            self.assertEqual([score.rank for score in first], [1, 2, 3, 4, 5, 6])
            self.assertIn(first[0].guess, self.guesses)

    def test_constrained_guesses_are_solutions(self):
        scores = rank_guesses(
            self.guesses, self.solutions, constrained=True
        )
        self.assertTrue({score.guess for score in scores}.issubset(self.solutions))

    def test_single_solution_is_immediate_best_guess(self):
        scores = rank_guesses(("AAAA",), ("ABCD",))
        self.assertEqual(scores[0].guess, "ABCD")

    def test_sampling_is_reproducible(self):
        first = sample_items(self.guesses, 3, seed=7)
        second = sample_items(self.guesses, 3, seed=7)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 3)
        self.assertEqual(sample_items(self.guesses, 0), list(self.guesses))

    def test_starter_can_solve_immediately(self):
        solver = Solver(self.guesses, self.solutions)
        result = solver.play("ABCD", starter="ABCD")
        self.assertTrue(result.solved)
        self.assertEqual(result.guesses, 1)

    def test_evaluation_metrics(self):
        solver = Solver(("ABCD",), ("ABCD",))
        result = evaluate(solver, ("ABCD",))
        self.assertEqual(
            result["metrics"],
            {
                "solutions_evaluated": 1,
                "solved": 1,
                "solve_rate": 1.0,
                "average_guesses": 1.0,
                "average_guesses_solved": 1.0,
                "worst_case_guesses": 1,
            },
        )

    def test_hard_mode_game_reuses_hints(self):
        solutions = ("ABCD", "ABCE")
        solver = Solver(
            solutions,
            solutions,
            constrained=True,
            hard_mode=True,
        )
        first = solver.play("ABCD", starter="ABCD")
        second = solver.play("ABCE", starter="ABCD")
        self.assertTrue(first.solved)
        self.assertTrue(second.solved)
        self.assertEqual(second.guesses, 2)
        history = []
        for turn in second.turns:
            constraints = HardModeConstraints.from_history(history)
            self.assertTrue(constraints.allows(turn.guess))
            history.append((turn.guess, turn.states))
        self.assertEqual(second.turns[0].states, feedback("ABCD", "ABCE"))

    def test_invalid_evaluation_inputs(self):
        solver = Solver(self.guesses, self.solutions)
        with self.assertRaises(ValueError):
            solver.play("ZZZZ")
        with self.assertRaises(ValueError):
            solver.play("ABCD", max_turns=0)
        with self.assertRaises(ValueError):
            solver.play("ABCD", starter="ZZZZ")
        with self.assertRaises(ValueError):
            evaluate(solver, ())


if __name__ == "__main__":
    unittest.main()
