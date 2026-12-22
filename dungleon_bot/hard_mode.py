from collections import Counter
from dataclasses import dataclass

from .feedback import (
    ABSENT,
    CORRECT,
    CORRECT_PLUS,
    PRESENT,
    PRESENT_PLUS,
    HistoryEntry,
)


@dataclass(frozen=True)
class HardModeConstraints:
    fixed_positions: tuple[tuple[int, str], ...]
    required_counts: tuple[tuple[str, int], ...]
    banned_characters: frozenset[str]

    @classmethod
    def from_history(cls, history: list[HistoryEntry]) -> "HardModeConstraints":
        fixed: dict[int, str] = {}
        required: dict[str, int] = {}
        revealed: set[str] = set()
        banned: set[str] = set()
        for guess, states in history:
            if len(guess) != len(states):
                raise ValueError("History guess and feedback lengths differ")
            current_required: Counter[str] = Counter()
            for index, (character, state) in enumerate(zip(guess, states)):
                if state in (CORRECT, CORRECT_PLUS):
                    previous = fixed.setdefault(index, character)
                    if previous != character:
                        raise ValueError("Contradictory fixed positions in history")
                    current_required[character] += 1
                    revealed.add(character)
                elif state in (PRESENT, PRESENT_PLUS):
                    current_required[character] += 1
                    revealed.add(character)
                elif state == ABSENT:
                    banned.add(character)
                else:
                    raise ValueError("Unknown feedback state in history")
            for character, count in current_required.items():
                required[character] = max(required.get(character, 0), count)
        banned.difference_update(revealed)
        return cls(
            fixed_positions=tuple(sorted(fixed.items())),
            required_counts=tuple(sorted(required.items())),
            banned_characters=frozenset(banned),
        )

    def allows(self, guess: str) -> bool:
        if any(
            index >= len(guess) or guess[index] != character
            for index, character in self.fixed_positions
        ):
            return False
        if any(character in self.banned_characters for character in guess):
            return False
        counts = Counter(guess)
        return all(
            counts[character] >= count
            for character, count in self.required_counts
        )
