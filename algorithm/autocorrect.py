"""
AutoCorrect Core Algorithm — Levenshtein Edit-Distance Dynamic Programming
Team 7 | BZ Project | Story: E-commerce Product Search (Amazon / Flipkart)

Implements two approaches side by side:
  1. Naive: Full-dictionary scan + full 2D matrix DP  -> O(V * M * L) time, O(M * L) DP aux space
  2. Optimized: Length-based candidate filtering (|len(w) - len(q)| <= T)
                + rolling-row DP (only 2 rows kept)  -> O(V * M * L) worst-case time,
                                                        O(min(M, L)) DP aux space

Note: Both approaches are mathematically guaranteed to return the exact same
suggestions and rankings for any (query, dictionary, max_distance).
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
import time
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class DictionaryEntry:
    """A dictionary term paired with its search frequency and optional category."""
    word: str
    frequency: int
    length: int
    category: str = "general"

    @staticmethod
    def from_raw(word: str, frequency: int, category: str = "general") -> "DictionaryEntry":
        norm = normalize_term(word)
        return DictionaryEntry(word=norm, frequency=int(frequency), length=len(norm), category=category)


@dataclass(frozen=True)
class Suggestion:
    """A candidate correction returned by the AutoCorrect engine."""
    word: str
    edit_distance: int
    frequency: int
    category: str = "general"

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class SearchResult:
    """Structured result including suggestions and measured performance telemetry."""
    algorithm: str
    query: str
    normalized_query: str
    max_distance: int
    exact_match: bool
    did_you_mean: Optional[str]
    suggestions: List[Suggestion]
    latency_ms: float
    total_dictionary_size: int
    candidates_evaluated: int
    candidates_eliminated: int
    dp_cells_computed: int
    peak_aux_cells: int
    peak_aux_bytes_est: int
    length_filter_ms: float = 0.0

    def to_dict(self) -> Dict:
        return {
            "algorithm": self.algorithm,
            "query": self.query,
            "normalized_query": self.normalized_query,
            "max_distance": self.max_distance,
            "exact_match": self.exact_match,
            "did_you_mean": self.did_you_mean,
            "suggestions": [s.to_dict() for s in self.suggestions],
            "latency_ms": round(self.latency_ms, 4),
            "length_filter_ms": round(self.length_filter_ms, 4),
            "total_dictionary_size": self.total_dictionary_size,
            "candidates_evaluated": self.candidates_evaluated,
            "candidates_eliminated": self.candidates_eliminated,
            "elimination_pct": round(
                (self.candidates_eliminated / self.total_dictionary_size * 100.0)
                if self.total_dictionary_size > 0
                else 0.0,
                2,
            ),
            "dp_cells_computed": self.dp_cells_computed,
            "peak_aux_cells": self.peak_aux_cells,
            "peak_aux_bytes_est": self.peak_aux_bytes_est,
        }


def normalize_term(text: str) -> str:
    """Lowercase and strip surrounding whitespace."""
    return text.strip().lower()


def levenshtein_full_matrix(a: str, b: str) -> Tuple[int, int, int]:
    """
    Naive Levenshtein edit distance using a full (M+1) x (N+1) 2D DP matrix.

    Recurrence:
      dp[i][0] = i                                   (i deletions)
      dp[0][j] = j                                   (j insertions)
      dp[i][j] = dp[i-1][j-1]                        if a[i-1] == b[j-1]
               = 1 + min(
                     dp[i-1][j],     # deletion
                     dp[i][j-1],     # insertion
                     dp[i-1][j-1],   # substitution
                 )                                   otherwise

    Returns:
      (distance, dp_cells_computed, peak_aux_cells)
    """
    m = len(a)
    n = len(b)
    if m == 0:
        return n, 0, n + 1
    if n == 0:
        return m, 0, m + 1

    # Allocate full (m+1) x (n+1) table -> O(M * L) auxiliary space
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    row0 = dp[0]
    for j in range(1, n + 1):
        row0[j] = j

    for i in range(1, m + 1):
        ai = a[i - 1]
        prev_row = dp[i - 1]
        curr_row = dp[i]
        for j in range(1, n + 1):
            cost = 0 if ai == b[j - 1] else 1
            best = prev_row[j] + 1          # deletion
            ins = curr_row[j - 1] + 1       # insertion
            sub = prev_row[j - 1] + cost    # substitution / match
            if ins < best:
                best = ins
            if sub < best:
                best = sub
            curr_row[j] = best

    return dp[m][n], m * n, (m + 1) * (n + 1)


def levenshtein_rolling_rows(a: str, b: str) -> Tuple[int, int, int]:
    """
    Space-optimized Levenshtein edit distance using only two rolling rows.
    Swaps inputs so row length is min(|a|, |b|) + 1 -> O(min(M, L)) auxiliary space.

    Returns:
      (distance, dp_cells_computed, peak_aux_cells)
    """
    m = len(a)
    n = len(b)
    if m == 0:
        return n, 0, 0
    if n == 0:
        return m, 0, 0
    if a == b:
        return 0, 0, 0

    # Ensure m <= n so rolling rows use O(min(M, L)) space
    if m > n:
        a, b = b, a
        m, n = n, m

    prev = list(range(m + 1))
    curr = [0] * (m + 1)

    for j in range(1, n + 1):
        bj = b[j - 1]
        curr[0] = j
        for i in range(1, m + 1):
            best = prev[i] + 1                               # insertion (into a)
            dele = curr[i - 1] + 1                           # deletion (from a)
            sub = prev[i - 1] + (0 if a[i - 1] == bj else 1) # substitution / match
            if dele < best:
                best = dele
            if sub < best:
                best = sub
            curr[i] = best
        prev, curr = curr, prev

    return prev[m], m * n, 2 * (m + 1)


def dp_matrix_trace(a: str, b: str) -> Dict:
    """
    Compute the full DP matrix and one optimal edit operation sequence
    for educational / live-demo visualization.
    """
    a_norm = normalize_term(a)
    b_norm = normalize_term(b)
    m, n = len(a_norm), len(b_norm)
    dp = [[0] * (n + 1) for _ in range(m + 1)]
    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            if a_norm[i - 1] == b_norm[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
            else:
                dp[i][j] = 1 + min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1])

    # Backtrack optimal path
    path: List[List[int]] = []
    ops: List[Dict] = []
    i, j = m, n
    while i > 0 or j > 0:
        path.append([i, j])
        if i > 0 and j > 0 and a_norm[i - 1] == b_norm[j - 1]:
            ops.append({"op": "match", "from": a_norm[i - 1], "to": b_norm[j - 1], "cost": 0})
            i -= 1
            j -= 1
        elif i > 0 and j > 0 and dp[i][j] == dp[i - 1][j - 1] + 1:
            ops.append({"op": "substitute", "from": a_norm[i - 1], "to": b_norm[j - 1], "cost": 1})
            i -= 1
            j -= 1
        elif i > 0 and dp[i][j] == dp[i - 1][j] + 1:
            ops.append({"op": "delete", "from": a_norm[i - 1], "to": "", "cost": 1})
            i -= 1
        else:
            ops.append({"op": "insert", "from": "", "to": b_norm[j - 1], "cost": 1})
            j -= 1
    path.append([0, 0])
    path.reverse()
    ops.reverse()

    return {
        "source": a_norm,
        "target": b_norm,
        "distance": dp[m][n],
        "matrix": dp,
        "path": path,
        "operations": ops,
        "full_matrix_cells": (m + 1) * (n + 1),
        "rolling_row_cells": 2 * (min(m, n) + 1) if (m > 0 and n > 0) else 0,
    }


def _rank_key(s: Suggestion) -> Tuple[int, int, str]:
    """Primary: edit distance ASC; Secondary: word frequency DESC; Tie-breaker: alphabetical."""
    return (s.edit_distance, -s.frequency, s.word)


def build_entries(dictionary: Iterable) -> List[DictionaryEntry]:
    """Normalize dict / tuple / DictionaryEntry inputs into DictionaryEntry objects."""
    entries: List[DictionaryEntry] = []
    if isinstance(dictionary, dict):
        for word, freq in dictionary.items():
            entries.append(DictionaryEntry.from_raw(word, freq))
    else:
        for item in dictionary:
            if isinstance(item, DictionaryEntry):
                entries.append(item)
            elif isinstance(item, dict):
                entries.append(
                    DictionaryEntry.from_raw(
                        item["word"], item.get("frequency", 1), item.get("category", "general")
                    )
                )
            elif isinstance(item, (tuple, list)):
                if len(item) == 2:
                    entries.append(DictionaryEntry.from_raw(item[0], item[1]))
                else:
                    entries.append(DictionaryEntry.from_raw(item[0], item[1], item[2]))
    return entries


# 8 bytes per integer reference in Python (64-bit platform approximation for comparison)
_BYTES_PER_CELL_EST = 8


def search_naive(
    query: str,
    dictionary: Sequence[DictionaryEntry],
    max_distance: int = 2,
    top_k: int = 5,
) -> SearchResult:
    """
    Naive AutoCorrect: evaluates full 2D matrix Levenshtein DP against EVERY dictionary word.
    """
    q = normalize_term(query)
    if max_distance < 0:
        raise ValueError("max_distance must be non-negative")

    total = len(dictionary)
    t0 = time.perf_counter()

    if not q:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="naive_full_matrix",
            query=query,
            normalized_query=q,
            max_distance=max_distance,
            exact_match=False,
            did_you_mean=None,
            suggestions=[],
            latency_ms=elapsed_ms,
            total_dictionary_size=total,
            candidates_evaluated=0,
            candidates_eliminated=0,
            dp_cells_computed=0,
            peak_aux_cells=0,
            peak_aux_bytes_est=0,
        )

    matches: List[Suggestion] = []
    dp_cells_total = 0
    peak_cells = 0
    exact_match = False

    for entry in dictionary:
        dist, cells, aux = levenshtein_full_matrix(q, entry.word)
        dp_cells_total += cells
        if aux > peak_cells:
            peak_cells = aux
        if dist == 0:
            exact_match = True
        if dist <= max_distance:
            matches.append(
                Suggestion(
                    word=entry.word,
                    edit_distance=dist,
                    frequency=entry.frequency,
                    category=entry.category,
                )
            )

    matches.sort(key=_rank_key)
    suggestions = matches[:top_k] if top_k > 0 else matches
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    # Never silently auto-correct: only propose "Did you mean?" when query isn't an exact match
    did_you_mean = None
    if not exact_match and suggestions:
        did_you_mean = suggestions[0].word

    return SearchResult(
        algorithm="naive_full_matrix",
        query=query,
        normalized_query=q,
        max_distance=max_distance,
        exact_match=exact_match,
        did_you_mean=did_you_mean,
        suggestions=suggestions,
        latency_ms=elapsed_ms,
        total_dictionary_size=total,
        candidates_evaluated=total,
        candidates_eliminated=0,
        dp_cells_computed=dp_cells_total,
        peak_aux_cells=peak_cells,
        peak_aux_bytes_est=peak_cells * _BYTES_PER_CELL_EST,
    )


def search_optimized(
    query: str,
    dictionary: Sequence[DictionaryEntry],
    max_distance: int = 2,
    top_k: int = 5,
) -> SearchResult:
    """
    Optimized AutoCorrect:
      1. Length-based candidate filtering: reject any word with |len(w) - len(q)| > max_distance
      2. Rolling-row DP: uses only O(min(M, L)) auxiliary space
    """
    q = normalize_term(query)
    if max_distance < 0:
        raise ValueError("max_distance must be non-negative")

    total = len(dictionary)
    t0 = time.perf_counter()

    if not q:
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return SearchResult(
            algorithm="optimized_filtered_rolling",
            query=query,
            normalized_query=q,
            max_distance=max_distance,
            exact_match=False,
            did_you_mean=None,
            suggestions=[],
            latency_ms=elapsed_ms,
            total_dictionary_size=total,
            candidates_evaluated=0,
            candidates_eliminated=0,
            dp_cells_computed=0,
            peak_aux_cells=0,
            peak_aux_bytes_est=0,
        )

    q_len = len(q)
    min_len = q_len - max_distance
    max_len = q_len + max_distance

    # Phase 1: length-based candidate filtering -> O(V)
    t_filter_start = time.perf_counter()
    candidates: List[DictionaryEntry] = [
        entry for entry in dictionary if min_len <= entry.length <= max_len
    ]
    filter_ms = (time.perf_counter() - t_filter_start) * 1000.0

    evaluated = len(candidates)
    eliminated = total - evaluated

    # Phase 2: rolling-row DP on surviving candidates only
    matches: List[Suggestion] = []
    dp_cells_total = 0
    peak_cells = 0
    exact_match = False

    for entry in candidates:
        dist, cells, aux = levenshtein_rolling_rows(q, entry.word)
        dp_cells_total += cells
        if aux > peak_cells:
            peak_cells = aux
        if dist == 0:
            exact_match = True
        if dist <= max_distance:
            matches.append(
                Suggestion(
                    word=entry.word,
                    edit_distance=dist,
                    frequency=entry.frequency,
                    category=entry.category,
                )
            )

    matches.sort(key=_rank_key)
    suggestions = matches[:top_k] if top_k > 0 else matches
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    did_you_mean = None
    if not exact_match and suggestions:
        did_you_mean = suggestions[0].word

    return SearchResult(
        algorithm="optimized_filtered_rolling",
        query=query,
        normalized_query=q,
        max_distance=max_distance,
        exact_match=exact_match,
        did_you_mean=did_you_mean,
        suggestions=suggestions,
        latency_ms=elapsed_ms,
        length_filter_ms=filter_ms,
        total_dictionary_size=total,
        candidates_evaluated=evaluated,
        candidates_eliminated=eliminated,
        dp_cells_computed=dp_cells_total,
        peak_aux_cells=peak_cells,
        peak_aux_bytes_est=peak_cells * _BYTES_PER_CELL_EST,
    )


def search_phrase_optimized(
    query: str,
    dictionary: Sequence[DictionaryEntry],
    max_distance: int = 2,
    top_k: int = 5,
) -> Dict:
    """
    E-commerce multi-word search helper (e.g. 'wireles headphons' -> 'wireless headphones').
    For single-token queries delegates straight to search_optimized.
    For multi-token queries corrects each token independently WITHOUT silently rewriting input.
    """
    cleaned = " ".join(query.strip().split())
    tokens = cleaned.split()
    if len(tokens) <= 1:
        single = search_optimized(cleaned, dictionary, max_distance=max_distance, top_k=top_k)
        return {
            "mode": "single_token",
            "query": query,
            "did_you_mean_phrase": single.did_you_mean,
            "exact_match": single.exact_match,
            "token_results": [single.to_dict()],
            "suggestions": [s.to_dict() for s in single.suggestions],
            "total_latency_ms": round(single.latency_ms, 4),
            "candidates_evaluated": single.candidates_evaluated,
            "candidates_eliminated": single.candidates_eliminated,
            "dp_cells_computed": single.dp_cells_computed,
            "peak_aux_cells": single.peak_aux_cells,
        }

    token_results = []
    suggested_tokens = []
    any_changed = False
    all_exact = True
    total_latency = 0.0
    total_eval = 0
    total_elim = 0
    total_dp = 0
    max_aux = 0

    for tok in tokens:
        res = search_optimized(tok, dictionary, max_distance=max_distance, top_k=top_k)
        token_results.append(res.to_dict())
        total_latency += res.latency_ms
        total_eval += res.candidates_evaluated
        total_elim += res.candidates_eliminated
        total_dp += res.dp_cells_computed
        if res.peak_aux_cells > max_aux:
            max_aux = res.peak_aux_cells
        if not res.exact_match:
            all_exact = False
            if res.did_you_mean:
                suggested_tokens.append(res.did_you_mean)
                any_changed = True
            else:
                suggested_tokens.append(res.normalized_query)
        else:
            suggested_tokens.append(res.normalized_query)

    did_you_mean_phrase = " ".join(suggested_tokens) if (not all_exact and any_changed) else None
    phrase_suggestions = []
    if did_you_mean_phrase:
        phrase_distance = sum(
            next(
                (s["edit_distance"] for s in result["suggestions"] if s["word"] == suggested),
                result["max_distance"],
            )
            for result, suggested in zip(token_results, suggested_tokens)
            if suggested in {s["word"] for s in result["suggestions"]}
        )
        phrase_frequency = max(
            (
                s["frequency"]
                for result, suggested in zip(token_results, suggested_tokens)
                for s in result["suggestions"]
                if s["word"] == suggested
            ),
            default=1,
        )
        phrase_suggestions = [{
            "word": did_you_mean_phrase,
            "edit_distance": phrase_distance,
            "frequency": phrase_frequency,
            "category": "phrase",
        }]

    return {
        "mode": "multi_token",
        "query": query,
        "did_you_mean_phrase": did_you_mean_phrase,
        "exact_match": all_exact,
        "token_results": token_results,
        "suggestions": phrase_suggestions,
        "total_latency_ms": round(total_latency, 4),
        "candidates_evaluated": total_eval,
        "candidates_eliminated": total_elim,
        "dp_cells_computed": total_dp,
        "peak_aux_cells": max_aux,
    }
