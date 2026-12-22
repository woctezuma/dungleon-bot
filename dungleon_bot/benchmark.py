import time
from collections.abc import Sequence

from .feedback import _feedback_uncached, feedback
from .solver import rank_guesses


def naive_complex_score(
    guess: str, solutions: Sequence[str], include_repeated: bool = True
) -> float:
    total = 0
    for actual in solutions:
        states = _feedback_uncached(guess, actual, include_repeated)
        remaining = sum(
            _feedback_uncached(guess, candidate, include_repeated) == states
            for candidate in solutions
        )
        total += remaining
    return total / len(solutions)


def benchmark_complex(
    guesses: Sequence[str],
    solutions: Sequence[str],
    include_repeated: bool = True,
) -> dict:
    if not guesses or not solutions:
        raise ValueError("Guesses and solutions must not be empty")
    feedback.cache_clear()
    started = time.perf_counter()
    optimized = rank_guesses(
        guesses,
        solutions,
        algorithm="complex",
        include_repeated=include_repeated,
    )
    optimized_seconds = time.perf_counter() - started
    started = time.perf_counter()
    naive = {
        guess: naive_complex_score(guess, solutions, include_repeated)
        for guess in guesses
    }
    naive_seconds = time.perf_counter() - started
    for score in optimized:
        expected = naive[score.guess]
        if abs(score.expected_remaining - expected) > 1e-9:
            raise AssertionError(f"Complex score mismatch for {score.guess}")
    return {
        "algorithm": "complex",
        "guesses_evaluated": len(guesses),
        "solutions": len(solutions),
        "include_repeated": include_repeated,
        "optimized_seconds": optimized_seconds,
        "naive_seconds": naive_seconds,
        "speedup": naive_seconds / optimized_seconds,
        "best_guess": optimized[0].guess,
        "best_expected_remaining": optimized[0].expected_remaining,
    }
