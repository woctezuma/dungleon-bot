import math
import random
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass

from .feedback import (
    BASE_VALUES,
    HistoryEntry,
    feedback,
    format_feedback,
    is_solved,
    states_to_code,
)
from .hard_mode import HardModeConstraints

ALGORITHMS = ("simple", "complex", "minmax", "maxentropy")


@dataclass(frozen=True)
class GuessMetrics:
    guess: str
    simple_score: int
    expected_remaining: float
    worst_remaining: int
    entropy: float


@dataclass(frozen=True)
class GuessScore:
    guess: str
    algorithm: str
    value: float
    simple_score: int
    expected_remaining: float
    worst_remaining: int
    entropy: float
    rank: int


@dataclass(frozen=True)
class Turn:
    guess: str
    states: tuple[int, ...]
    remaining: int

    def to_dict(self) -> dict:
        return {
            "guess": self.guess,
            "feedback": format_feedback(self.states),
            "states": list(self.states),
            "remaining": self.remaining,
        }


@dataclass(frozen=True)
class GameResult:
    solution: str
    solved: bool
    turns: tuple[Turn, ...]

    @property
    def guesses(self) -> int:
        return len(self.turns)

    def to_dict(self) -> dict:
        return {
            "solution": self.solution,
            "solved": self.solved,
            "guesses": self.guesses,
            "turns": [turn.to_dict() for turn in self.turns],
        }


def score_guess(
    guess: str, solutions: Sequence[str], include_repeated: bool = True
) -> GuessMetrics:
    if not solutions:
        raise ValueError("At least one solution is required")
    partitions: Counter[int] = Counter()
    simple_score = 0
    for solution in solutions:
        states = feedback(guess, solution, include_repeated)
        partitions[states_to_code(states, include_repeated)] += 1
        simple_score += sum(BASE_VALUES[state] for state in states)
    total = len(solutions)
    expected = sum(count * count for count in partitions.values()) / total
    entropy = -sum(
        (count / total) * math.log2(count / total)
        for count in partitions.values()
    )
    return GuessMetrics(
        guess=guess,
        simple_score=simple_score,
        expected_remaining=expected,
        worst_remaining=max(partitions.values()),
        entropy=entropy,
    )


def score_guesses(
    guesses: Sequence[str],
    solutions: Sequence[str],
    include_repeated: bool = True,
) -> list[GuessMetrics]:
    return [
        score_guess(guess, solutions, include_repeated) for guess in guesses
    ]


def rank_metrics(
    metrics: Sequence[GuessMetrics], algorithm: str = "maxentropy"
) -> list[GuessScore]:
    if algorithm not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm: {algorithm}")
    if not metrics:
        raise ValueError("At least one guess is required")

    def value(metric: GuessMetrics) -> float:
        if algorithm == "simple":
            return float(metric.simple_score)
        if algorithm == "complex":
            return metric.expected_remaining
        if algorithm == "minmax":
            return float(metric.worst_remaining)
        return metric.entropy

    def sort_key(metric: GuessMetrics) -> tuple:
        if algorithm == "simple":
            return (
                -metric.simple_score,
                metric.expected_remaining,
                -metric.entropy,
                metric.guess,
            )
        if algorithm == "complex":
            return (
                metric.expected_remaining,
                -metric.entropy,
                metric.worst_remaining,
                metric.guess,
            )
        if algorithm == "minmax":
            return (
                metric.worst_remaining,
                metric.expected_remaining,
                -metric.entropy,
                metric.guess,
            )
        return (
            -metric.entropy,
            metric.expected_remaining,
            metric.worst_remaining,
            metric.guess,
        )

    ordered = sorted(metrics, key=sort_key)
    return [
        GuessScore(
            guess=metric.guess,
            algorithm=algorithm,
            value=value(metric),
            simple_score=metric.simple_score,
            expected_remaining=metric.expected_remaining,
            worst_remaining=metric.worst_remaining,
            entropy=metric.entropy,
            rank=rank,
        )
        for rank, metric in enumerate(ordered, start=1)
    ]


def rank_guesses(
    guesses: Sequence[str],
    solutions: Sequence[str],
    algorithm: str = "maxentropy",
    constrained: bool = False,
    include_repeated: bool = True,
    limit: int | None = None,
) -> list[GuessScore]:
    if not solutions:
        raise ValueError("At least one solution is required")
    if len(solutions) == 1:
        return rank_metrics(
            [score_guess(solutions[0], solutions, include_repeated)], algorithm
        )
    candidates = list(solutions if constrained else guesses)
    if limit is not None:
        candidates = candidates[:limit]
    if not candidates:
        raise ValueError("At least one guess is required")
    return rank_metrics(
        score_guesses(candidates, solutions, include_repeated), algorithm
    )


def sample_items(
    items: Sequence[str], limit: int | None, seed: int = 0
) -> list[str]:
    if limit is None or limit <= 0 or limit >= len(items):
        return list(items)
    indices = sorted(random.Random(seed).sample(range(len(items)), limit))
    return [items[index] for index in indices]


class Solver:
    def __init__(
        self,
        guesses: Sequence[str],
        solutions: Sequence[str],
        algorithm: str = "maxentropy",
        constrained: bool = False,
        hard_mode: bool = False,
        include_repeated: bool = True,
        guess_limit: int | None = None,
    ) -> None:
        if algorithm not in ALGORITHMS:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        if not guesses or not solutions:
            raise ValueError("Guesses and solutions must not be empty")
        self.guesses = tuple(guesses)
        self.solutions = tuple(solutions)
        self.algorithm = algorithm
        self.constrained = constrained
        self.hard_mode = hard_mode
        self.include_repeated = include_repeated
        self.guess_limit = guess_limit
        self._solution_set = frozenset(solutions)

    def suggest(
        self, remaining: Sequence[str], history: list[HistoryEntry]
    ) -> str:
        if not remaining:
            raise ValueError("No solutions remain")
        if len(remaining) == 1:
            return remaining[0]
        candidates = list(remaining if self.constrained else self.guesses)
        if self.hard_mode:
            constraints = HardModeConstraints.from_history(history)
            candidates = [
                guess for guess in candidates if constraints.allows(guess)
            ]
        if self.guess_limit is not None and self.guess_limit > 0:
            candidates = candidates[: self.guess_limit]
        if not candidates:
            raise ValueError("No guesses satisfy the current constraints")
        return rank_guesses(
            candidates,
            remaining,
            algorithm=self.algorithm,
            include_repeated=self.include_repeated,
        )[0].guess

    def play(
        self, solution: str, max_turns: int = 6, starter: str | None = None
    ) -> GameResult:
        if solution not in self._solution_set:
            raise ValueError("Solution is not in the selected solution list")
        if max_turns < 1:
            raise ValueError("max_turns must be positive")
        if starter is not None and starter not in self.guesses:
            raise ValueError("Starter is not in the guess list")
        remaining = list(self.solutions)
        history: list[HistoryEntry] = []
        turns: list[Turn] = []
        for turn_index in range(max_turns):
            if turn_index == 0 and starter is not None:
                guess = starter
            else:
                guess = self.suggest(remaining, history)
            states = feedback(guess, solution, self.include_repeated)
            history.append((guess, states))
            remaining = [
                candidate
                for candidate in remaining
                if feedback(guess, candidate, self.include_repeated) == states
            ]
            turns.append(Turn(guess, states, len(remaining)))
            if is_solved(states):
                return GameResult(solution, True, tuple(turns))
            if not remaining:
                raise RuntimeError("Feedback eliminated every remaining solution")
        return GameResult(solution, False, tuple(turns))


def evaluate(
    solver: Solver,
    solutions: Sequence[str],
    max_turns: int = 6,
    starter: str | None = None,
) -> dict:
    if not solutions:
        raise ValueError("At least one solution is required")
    games = [solver.play(solution, max_turns, starter) for solution in solutions]
    solved = [game for game in games if game.solved]
    guess_counts = [game.guesses for game in games]
    solved_counts = [game.guesses for game in solved]
    return {
        "metrics": {
            "solutions_evaluated": len(games),
            "solved": len(solved),
            "solve_rate": len(solved) / len(games),
            "average_guesses": sum(guess_counts) / len(games),
            "average_guesses_solved": (
                sum(solved_counts) / len(solved_counts) if solved_counts else None
            ),
            "worst_case_guesses": max(guess_counts),
        },
        "failures": [game.solution for game in games if not game.solved],
        "games": [game.to_dict() for game in games],
    }


def score_to_dict(score: GuessScore) -> dict:
    return asdict(score)
