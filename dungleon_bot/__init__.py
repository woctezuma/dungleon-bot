__version__ = "1.0.0"

from .feedback import feedback, feedback_code, format_feedback, parse_feedback
from .solver import GameResult, GuessScore, Solver, evaluate, rank_guesses

__all__ = [
    "GameResult",
    "GuessScore",
    "Solver",
    "evaluate",
    "feedback",
    "feedback_code",
    "format_feedback",
    "parse_feedback",
    "rank_guesses",
]
