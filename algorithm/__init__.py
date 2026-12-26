
"""Core AutoCorrect algorithm package for Team 7 (BZ Project)."""

from .autocorrect import (
    DictionaryEntry,
    Suggestion,
    SearchResult,
    levenshtein_full_matrix,
    levenshtein_rolling_rows,
    dp_matrix_trace,
    search_naive,
    search_optimized,
    search_phrase_optimized,
)

__all__ = [
    "DictionaryEntry",
    "Suggestion",
    "SearchResult",
    "levenshtein_full_matrix",
    "levenshtein_rolling_rows",
    "dp_matrix_trace",
    "search_naive",
    "search_optimized",
    "search_phrase_optimized",
]

