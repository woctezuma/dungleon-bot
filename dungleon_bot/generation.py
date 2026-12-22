import csv
import hashlib
import json
from pathlib import Path

from . import __version__
from .data import DataSet, data_report
from .solver import ALGORITHMS, rank_metrics, sample_items, score_guesses


def _json_text(value: dict) -> str:
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def _write_csv(path: Path, metrics, rankings) -> None:
    rank_maps = {
        algorithm: {score.guess: score.rank for score in scores}
        for algorithm, scores in rankings.items()
    }
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(
            [
                "guess",
                "simple_score",
                "expected_remaining",
                "worst_remaining",
                "entropy",
                *[f"{algorithm}_rank" for algorithm in ALGORITHMS],
            ]
        )
        for metric in sorted(metrics, key=lambda item: item.guess):
            writer.writerow(
                [
                    metric.guess,
                    metric.simple_score,
                    format(metric.expected_remaining, ".12g"),
                    metric.worst_remaining,
                    format(metric.entropy, ".12g"),
                    *[
                        rank_maps[algorithm][metric.guess]
                        for algorithm in ALGORITHMS
                    ],
                ]
            )


def generate_results(
    data: DataSet,
    output_dir: str | Path,
    guess_limit: int | None = 64,
    solution_limit: int | None = 256,
    seed: int = 0,
    include_repeated: bool = True,
) -> dict:
    root = Path(output_dir)
    root.mkdir(parents=True, exist_ok=True)
    solutions = sample_items(data.solutions, solution_limit, seed)
    guesses = sample_items(data.guesses, guess_limit, seed)
    constrained_guesses = sample_items(solutions, guess_limit, seed + 1)
    modes = {
        "constrained": constrained_guesses,
        "unconstrained": guesses,
    }
    summary_rows = []
    outputs = []
    mode_counts = {}
    for mode, candidates in modes.items():
        if not candidates:
            raise ValueError(f"No candidates available for {mode} mode")
        metrics = score_guesses(candidates, solutions, include_repeated)
        rankings = {
            algorithm: rank_metrics(metrics, algorithm)
            for algorithm in ALGORITHMS
        }
        csv_path = root / f"{mode}-scores.csv"
        _write_csv(csv_path, metrics, rankings)
        outputs.append(csv_path)
        mode_counts[mode] = {
            "guesses_evaluated": len(candidates),
            "solutions": len(solutions),
        }
        for algorithm, scores in rankings.items():
            best = scores[0]
            summary_rows.append(
                {
                    "mode": mode,
                    "algorithm": algorithm,
                    "best_guess": best.guess,
                    "value": best.value,
                    "expected_remaining": best.expected_remaining,
                    "worst_remaining": best.worst_remaining,
                    "entropy": best.entropy,
                }
            )
    report = data_report(data)
    summary = [
        "# Dungleon Bot results",
        "",
        "## Data",
        "",
        f"- Word length: {report['word_length']}",
        f"- Solutions evaluated: {len(solutions)}",
        f"- Repeated-character feedback: {str(include_repeated).lower()}",
        f"- Random seed: {seed}",
        "",
        "| File | SHA-256 |",
        "| --- | --- |",
    ]
    for name, digest in sorted(report["sha256"].items()):
        summary.append(f"| {name} | `{digest}` |")
    summary.extend(
        [
            "",
            "## Best guesses",
            "",
            "| Mode | Algorithm | Guess | Value | Expected remaining | Worst remaining | Entropy |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in summary_rows:
        summary.append(
            f"| {row['mode']} | {row['algorithm']} | `{row['best_guess']}` "
            f"| {row['value']:.6f} | {row['expected_remaining']:.6f} "
            f"| {row['worst_remaining']} | {row['entropy']:.6f} |"
        )
    summary_path = root / "summary.md"
    summary_path.write_text("\n".join(summary) + "\n", encoding="utf-8")
    outputs.append(summary_path)
    metadata = {
        "version": __version__,
        "data": report,
        "settings": {
            "guess_limit": guess_limit or 0,
            "solution_limit": solution_limit or 0,
            "seed": seed,
            "include_repeated": include_repeated,
        },
        "modes": mode_counts,
        "best_guesses": summary_rows,
        "outputs": {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in outputs
        },
    }
    metadata_path = root / "metadata.json"
    metadata_path.write_text(_json_text(metadata), encoding="utf-8")
    return metadata
