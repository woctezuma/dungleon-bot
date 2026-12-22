> [!Note]
> I recommend to use the code at [`woctezuma/3b1b-wordle-solver`][wordle-3b1b-solver], which is much faster for Wordle!

# Dungleon Bot

This repository contains a standard-library Python solver for Dungleon. It ranks starter guesses, simulates complete games, supports hard mode and repeated-character `+` feedback, and generates reproducible result files.

[![Dungleon][img-cover]][game]

## Requirements

- Python 3.10 or newer.
- No runtime dependencies.

Run directly from the repository root:

```bash
python -m dungleon_bot --help
```

Or install the console script:

```bash
python -m pip install .
dungleon-bot --help
```

## Characters

[![Sprites][img-sprites]][img-sprites-original]

As official emojis:
:bow_and_arrow: :bat: :moneybag: :yellow_circle: :dragon_face: :frog: :japanese_goblin: :crown: 🧙‍♀️ :imp: :japanese_ogre: :skull: :spider: :bust_in_silhouette: 🤡 :trophy: :man_farmer: :person_fencing: 🧙‍♂️ :zombie:

See [`data/README.md`](data/README.md) for the letter encoding.

## Feedback

Each tile has one of five states:

| Code | Meaning |
| --- | --- |
| `x` | The character is absent. |
| `y` | The character is present in another position. |
| `g` | The character is in the correct position. |
| `Y` | The character is present, and the answer has more copies than the guess. |
| `G` | The character is correct, and the answer has more copies than the guess. |

Every non-grey tile of a repeated character receives `+` when the answer contains more copies than the guess. Extra copies to the left or right are handled. Use `--no-repeated-feedback` to collapse `Y`/`G` into `y`/`g` for comparison with the original three-color model.

Hard mode keeps correct characters in their positions, requires revealed characters in later guesses, and excludes grey characters. Repeated requirements are counted rather than treated as a single character.

## Algorithms

- `Simple` maximizes feedback points: orange/`g` = 2, blue/`y` = 1, grey/`x` = 0. `+` does not change the base score.
- `Complex` minimizes the expected number of remaining solutions after the guess.
- `MinMax` minimizes the largest remaining-solution partition, then uses expected size and entropy as tie-breakers.
- `MaxEntropy` maximizes the entropy of the feedback partition.

All algorithms share one feedback partition per candidate guess. In particular, `Complex` no longer rescans the full solution list for every possible feedback, reducing its ranking pass from **O(G × S²)** to **O(G × S)**. A bounded cache also reuses feedback during repeated game simulations.

Candidates can be constrained to valid solutions with `--constrained`; otherwise the larger guess list is used.

## Usage

All commands accept `--data-dir`, defaulting to `data`. Sampling is deterministic for a given `--seed`. Limits are non-negative and `0` means all items.

### Validate data

```bash
python -m dungleon_bot validate-data --data-dir data
```

Validation checks counts, uniqueness, word lengths, alphabet, subset relationships, and computes SHA-256 hashes.

### Rank starter guesses

```bash
python -m dungleon_bot rank \
  --data-dir data \
  --algorithm maxentropy \
  --guess-limit 64 \
  --solution-limit 256 \
  --top 10
```

Add `--constrained` for valid-solution guesses or `--no-repeated-feedback` for legacy three-color feedback. Use `--output ranking.json` to write the JSON result to a file.

### Evaluate complete games

```bash
python -m dungleon_bot evaluate \
  --data-dir data \
  --algorithm maxentropy \
  --solution-set seen \
  --solution-limit 32 \
  --guess-limit 32 \
  --max-turns 6 \
  --hard-mode
```

The JSON output includes solve rate, average guesses, average guesses for solved games, worst-case guesses, failures, and every turn. `--solution-set all` uses the exhaustive list; `--starter ABCDE` sets a fixed first guess.

### Generate reproducible results

```bash
python -m dungleon_bot generate \
  --data-dir data \
  --output-dir results \
  --guess-limit 64 \
  --solution-limit 256 \
  --seed 0
```

This evaluates both constrained and unconstrained modes and writes:

- `constrained-scores.csv` and `unconstrained-scores.csv`: every metric and all four algorithm ranks;
- `summary.md`: the best guess for each algorithm and mode;
- `metadata.json`: data hashes, snapshot information, sampling settings, counts, and output hashes.

The generator computes each feedback partition once and derives all four rankings from it. Output is byte-for-byte reproducible for identical inputs and settings. For a full run, use `--guess-limit 0 --solution-limit 0`; the full unconstrained pass evaluates 20,258 guesses against 3,268 solutions and can take substantial time.

### Refresh data and results

1. Replace `data/dungleon_solutions.seen.txt` or `data/dungleon_solutions.txt` with the newly compiled lists.
2. Update the date, puzzle number, counts, and exclusions in `data/snapshot.json` and `data/README.md`.
3. Run `python -m dungleon_bot validate-data --data-dir data`.
4. Regenerate with `python -m dungleon_bot generate --data-dir data --output-dir results` using either documented limits or `0` for all items.

The data snapshot currently covers seen solutions through Dungleon n°576 on September 4, 2023. Generated metadata records the exact input hashes so older and newer results cannot be confused.

### Benchmark `Complex`

```bash
python -m dungleon_bot benchmark \
  --data-dir data \
  --guess-limit 8 \
  --solution-limit 64 \
  --output benchmark.json
```

The benchmark runs the original quadratic rescan without a cache and the optimized one-pass implementation with a cold cache. It verifies that both produce the same expected-remaining score for every candidate before reporting timings and speedup.

## Tests

```bash
python -m compileall -q dungleon_bot tests
python -m unittest discover -s tests -v
```

CI runs the tests on Python 3.10 and 3.12, validates the checked-in data, and smoke-tests ranking, benchmarking, evaluation, and generation.

## Historical results

These images predate the reproducible CSV/JSON generator.

### Constrained

- `Simple`
![Simple][results-constrained-simple]
- `Complex`
![Complex][results-constrained-complex]
- `MinMax`
![MinMax][results-constrained-minmax]
- `MaxEntropy`
![MaxEnt][results-constrained-maxent]

### Unconstrained

- `Simple`
![Simple][results-unconstrained-simple]
- `Complex`
![Complex][results-unconstrained-complex]
- `MinMax`
![MinMax][results-unconstrained-minmax]
- `MaxEntropy`
![MaxEntropy][results-unconstrained-maxent]

## Future work

- Add the special cake character and six-character dungeons to the data model.
- Add Gauntlet mode, where three dungeons share at least one character.
- Add interactive play with manually entered `xygYG` feedback.

## References

- The [official website and rules][game]
- A study of [the hidden rules][dungleon-rules] of Dungleon
- Solvers for [Wordle][wordle-game]:
  - Tyler Glaiel, [The mathematically optimal first guess in Wordle][wordle-bot-cpp-blog-post], December 2021
  - [`TylerGlaiel/wordlebot`][wordle-bot-cpp] (`Simple`, `Complex`, `MinMax` in C++)
  - [`GillesVandewiele/Wordle-Bot`][wordle-bot-python] (`MaxEntropy` in Python)
  - [`woctezuma/Wordle-Bot`][wordle-bot-python-fork]: my (slow) fork.

[game]: <https://www.dungleon.com/>
[img-cover]: <https://github.com/woctezuma/dungleon-bot/wiki/img/cover.png>
[img-sprites]: <https://github.com/woctezuma/dungleon-bot/wiki/img/sprites/big.png>
[img-sprites-original]: <https://www.dungleon.com/images/elements/big/sprites.png>
[dungleon-rules]: <https://github.com/woctezuma/dungleon>
[wordle-game]: <https://www.nytimes.com/games/wordle>
[wordle-bot-cpp-blog-post]: <https://medium.com/@tglaiel/the-mathematically-optimal-first-guess-in-wordle-cbcb03c19b0a>
[wordle-bot-cpp]: <https://github.com/TylerGlaiel/wordlebot>
[wordle-bot-python]: <https://github.com/GillesVandewiele/Wordle-Bot>
[wordle-bot-python-fork]: <https://github.com/woctezuma/Wordle-Bot>
[wordle-3b1b-solver]: <https://github.com/woctezuma/3b1b-wordle-solver>
[results-constrained-simple]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/constrained/cpp_simple.png>
[results-constrained-complex]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/constrained/cpp_complex.png>
[results-constrained-minmax]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/constrained/cpp_minmax.png>
[results-constrained-maxent]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/constrained/python_maxent.png>
[results-unconstrained-simple]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/unconstrained/cpp_simple.png>
[results-unconstrained-complex]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/unconstrained/cpp_complex.png>
[results-unconstrained-minmax]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/unconstrained/cpp_minmax.png>
[results-unconstrained-maxent]: <https://github.com/woctezuma/dungleon-bot/wiki/img/results/unconstrained/python_maxent.png>
