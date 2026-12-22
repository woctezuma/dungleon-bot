import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

ALPHABET = frozenset("ABCDEFGHIKMNORSTVWXZ")


@dataclass(frozen=True)
class DataSet:
    guesses: tuple[str, ...]
    solutions: tuple[str, ...]
    seen_solutions: tuple[str, ...]
    hashes: dict[str, str]
    snapshot: dict


def _read_words(path: Path) -> tuple[tuple[str, ...], str]:
    raw = path.read_bytes()
    words = tuple(
        line.strip().upper()
        for line in raw.decode("utf-8-sig").splitlines()
        if line.strip()
    )
    if not words:
        raise ValueError(f"No words found in {path}")
    if len(set(words)) != len(words):
        raise ValueError(f"Duplicate words found in {path}")
    invalid = sorted(set("".join(words)) - ALPHABET)
    if invalid:
        raise ValueError(f"Unsupported characters in {path}: {''.join(invalid)}")
    lengths = {len(word) for word in words}
    if len(lengths) != 1:
        raise ValueError(f"Inconsistent word lengths in {path}: {sorted(lengths)}")
    return words, hashlib.sha256(raw).hexdigest()


def load_data(
    data_dir: str | Path, solutions_file: str = "dungleon_solutions.txt"
) -> DataSet:
    root = Path(data_dir)
    paths = {
        "guesses": root / "dungleon_guesses.txt",
        "solutions": root / solutions_file,
        "seen_solutions": root / "dungleon_solutions.seen.txt",
    }
    loaded = {name: _read_words(path) for name, path in paths.items()}
    words = {name: value[0] for name, value in loaded.items()}
    lengths = {len(value[0]) for value in words.values()}
    if len(lengths) != 1:
        raise ValueError("Guess and solution files must use the same word length")
    if not set(words["solutions"]).issubset(words["guesses"]):
        raise ValueError("Every solution must also be a valid guess")
    if not set(words["seen_solutions"]).issubset(words["solutions"]):
        raise ValueError("Every seen solution must be in the selected solution file")
    snapshot_path = root / "snapshot.json"
    snapshot = json.loads(snapshot_path.read_text()) if snapshot_path.exists() else {}
    return DataSet(
        guesses=words["guesses"],
        solutions=words["solutions"],
        seen_solutions=words["seen_solutions"],
        hashes={name: value[1] for name, value in loaded.items()},
        snapshot=snapshot,
    )


def data_report(data: DataSet) -> dict:
    return {
        "counts": {
            "guesses": len(data.guesses),
            "solutions": len(data.solutions),
            "seen_solutions": len(data.seen_solutions),
        },
        "word_length": len(data.guesses[0]),
        "alphabet": "".join(sorted(set("".join(data.guesses)))),
        "sha256": data.hashes,
        "snapshot": data.snapshot,
    }
