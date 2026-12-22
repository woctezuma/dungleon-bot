import argparse
import json
from pathlib import Path

from . import __version__
from .benchmark import benchmark_complex
from .data import data_report, load_data
from .generation import generate_results
from .solver import (
    ALGORITHMS,
    Solver,
    evaluate,
    rank_guesses,
    sample_items,
    score_to_dict,
)


def _add_data_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--solutions-file", default="dungleon_solutions.txt")


def _add_sampling_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--guess-limit", type=int, default=64)
    parser.add_argument("--solution-limit", type=int, default=256)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--no-repeated-feedback",
        action="store_true",
        help="Collapse + feedback into ordinary orange/blue feedback",
    )


def _add_output_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", type=Path)


def _emit(payload: dict, output: Path | None) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
    else:
        print(text, end="")


def _limits(args: argparse.Namespace) -> tuple[int | None, int | None]:
    if args.guess_limit < 0 or args.solution_limit < 0:
        raise ValueError("Limits must be non-negative; zero means all")
    return args.guess_limit or None, args.solution_limit or None


def _validate_data(args: argparse.Namespace) -> None:
    _emit(data_report(load_data(args.data_dir, args.solutions_file)), args.output)


def _rank(args: argparse.Namespace) -> None:
    guess_limit, solution_limit = _limits(args)
    data = load_data(args.data_dir, args.solutions_file)
    solutions = sample_items(data.solutions, solution_limit, args.seed)
    if args.constrained:
        candidates = sample_items(solutions, guess_limit, args.seed + 1)
    else:
        candidates = sample_items(data.guesses, guess_limit, args.seed)
    scores = rank_guesses(
        candidates,
        solutions,
        algorithm=args.algorithm,
        include_repeated=not args.no_repeated_feedback,
    )
    _emit(
        {
            "algorithm": args.algorithm,
            "constrained": args.constrained,
            "include_repeated": not args.no_repeated_feedback,
            "guesses_evaluated": len(candidates),
            "solutions": len(solutions),
            "seed": args.seed,
            "results": [score_to_dict(score) for score in scores[: args.top]],
        },
        args.output,
    )


def _evaluate(args: argparse.Namespace) -> None:
    guess_limit, solution_limit = _limits(args)
    data = load_data(args.data_dir, args.solutions_file)
    source = data.seen_solutions if args.solution_set == "seen" else data.solutions
    solutions = sample_items(source, solution_limit, args.seed)
    guesses = sample_items(data.guesses, guess_limit, args.seed + 1)
    solver = Solver(
        guesses,
        solutions,
        algorithm=args.algorithm,
        constrained=args.constrained,
        hard_mode=args.hard_mode,
        include_repeated=not args.no_repeated_feedback,
    )
    result = evaluate(solver, solutions, args.max_turns, args.starter)
    result["settings"] = {
        "algorithm": args.algorithm,
        "constrained": args.constrained,
        "hard_mode": args.hard_mode,
        "include_repeated": not args.no_repeated_feedback,
        "solution_set": args.solution_set,
        "seed": args.seed,
        "max_turns": args.max_turns,
    }
    _emit(result, args.output)


def _benchmark(args: argparse.Namespace) -> None:
    guess_limit, solution_limit = _limits(args)
    data = load_data(args.data_dir, args.solutions_file)
    guesses = sample_items(data.guesses, guess_limit, args.seed)
    solutions = sample_items(data.solutions, solution_limit, args.seed + 1)
    result = benchmark_complex(
        guesses, solutions, include_repeated=not args.no_repeated_feedback
    )
    result["seed"] = args.seed
    _emit(result, args.output)


def _generate(args: argparse.Namespace) -> None:
    guess_limit, solution_limit = _limits(args)
    data = load_data(args.data_dir, args.solutions_file)
    metadata = generate_results(
        data,
        args.output_dir,
        guess_limit=guess_limit,
        solution_limit=solution_limit,
        seed=args.seed,
        include_repeated=not args.no_repeated_feedback,
    )
    _emit(metadata, args.output)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="dungleon-bot")
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate = subparsers.add_parser("validate-data")
    _add_data_arguments(validate)
    _add_output_argument(validate)
    validate.set_defaults(handler=_validate_data)

    rank = subparsers.add_parser("rank")
    _add_data_arguments(rank)
    _add_sampling_arguments(rank)
    _add_output_argument(rank)
    rank.add_argument("--algorithm", choices=ALGORITHMS, default="maxentropy")
    rank.add_argument("--constrained", action="store_true")
    rank.add_argument("--top", type=int, default=10)
    rank.set_defaults(handler=_rank)

    play = subparsers.add_parser("evaluate")
    _add_data_arguments(play)
    _add_sampling_arguments(play)
    _add_output_argument(play)
    play.add_argument("--algorithm", choices=ALGORITHMS, default="maxentropy")
    play.add_argument("--constrained", action="store_true")
    play.add_argument("--hard-mode", action="store_true")
    play.add_argument("--solution-set", choices=("all", "seen"), default="seen")
    play.add_argument("--max-turns", type=int, default=6)
    play.add_argument("--starter")
    play.set_defaults(handler=_evaluate)

    benchmark = subparsers.add_parser("benchmark")
    _add_data_arguments(benchmark)
    _add_sampling_arguments(benchmark)
    _add_output_argument(benchmark)
    benchmark.set_defaults(handler=_benchmark)

    generate = subparsers.add_parser("generate")
    _add_data_arguments(generate)
    _add_sampling_arguments(generate)
    _add_output_argument(generate)
    generate.add_argument("--output-dir", type=Path, default=Path("results"))
    generate.set_defaults(handler=_generate)
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        args.handler(args)
    except (ValueError, RuntimeError) as error:
        parser.exit(2, f"error: {error}\n")
