from collections import Counter
from collections.abc import Sequence
from functools import lru_cache

ABSENT = 0
PRESENT = 1
CORRECT = 2
PRESENT_PLUS = 3
CORRECT_PLUS = 4

FEEDBACK_CHARACTERS = "xygYG"
BASE_VALUES = {
    ABSENT: 0,
    PRESENT: 1,
    CORRECT: 2,
    PRESENT_PLUS: 1,
    CORRECT_PLUS: 2,
}

HistoryEntry = tuple[str, tuple[int, ...]]


def validate_pair(guess: str, solution: str) -> None:
    if not guess or len(guess) != len(solution):
        raise ValueError("Guess and solution must have the same non-zero length")


def _feedback_uncached(
    guess: str, solution: str, include_repeated: bool = True
) -> tuple[int, ...]:
    validate_pair(guess, solution)
    states = [
        CORRECT if guessed == actual else -1
        for guessed, actual in zip(guess, solution)
    ]
    remaining = Counter(solution)
    for index, state in enumerate(states):
        if state == CORRECT:
            remaining[guess[index]] -= 1
    for index, state in enumerate(states):
        if state != -1:
            continue
        character = guess[index]
        if remaining[character] > 0:
            states[index] = PRESENT
            remaining[character] -= 1
        else:
            states[index] = ABSENT
    if include_repeated:
        guess_counts = Counter(guess)
        solution_counts = Counter(solution)
        for index, character in enumerate(guess):
            if solution_counts[character] <= guess_counts[character]:
                continue
            if states[index] == PRESENT:
                states[index] = PRESENT_PLUS
            elif states[index] == CORRECT:
                states[index] = CORRECT_PLUS
    return tuple(states)


@lru_cache(maxsize=100000)
def feedback(
    guess: str, solution: str, include_repeated: bool = True
) -> tuple[int, ...]:
    return _feedback_uncached(guess, solution, include_repeated)


def states_to_code(states: Sequence[int], include_repeated: bool = True) -> int:
    base = 5 if include_repeated else 3
    code = 0
    multiplier = 1
    for state in states:
        normalized = state
        if not include_repeated:
            if state == PRESENT_PLUS:
                normalized = PRESENT
            elif state == CORRECT_PLUS:
                normalized = CORRECT
        code += normalized * multiplier
        multiplier *= base
    return code


def feedback_code(
    guess: str, solution: str, include_repeated: bool = True
) -> int:
    return states_to_code(
        feedback(guess, solution, include_repeated), include_repeated
    )


def format_feedback(states: Sequence[int]) -> str:
    if any(state not in range(len(FEEDBACK_CHARACTERS)) for state in states):
        raise ValueError("Unknown feedback state")
    return "".join(FEEDBACK_CHARACTERS[state] for state in states)


def parse_feedback(value: str) -> tuple[int, ...]:
    try:
        return tuple(FEEDBACK_CHARACTERS.index(character) for character in value)
    except ValueError as error:
        raise ValueError("Feedback must use only x, y, g, Y, and G") from error


def is_solved(states: Sequence[int]) -> bool:
    return bool(states) and all(
        state in (CORRECT, CORRECT_PLUS) for state in states
    )


def consistent_with_history(
    solution: str,
    history: Sequence[HistoryEntry],
    include_repeated: bool = True,
) -> bool:
    return all(
        feedback(guess, solution, include_repeated) == states
        for guess, states in history
    )
