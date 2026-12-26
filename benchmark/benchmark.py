"""
Python AutoCorrect Benchmark (Matches the exact API implementation)
Team 7 | BZ Project

Measures average latency, DP calculations, candidates eliminated, peak tracemalloc
auxiliary memory (MB), and Precision@5 on identical shared datasets:
  - benchmark/datasets/dict_500k.tsv
  - benchmark/datasets/queries_100.tsv

Usage:
  python benchmark/benchmark.py           # Runs 1,000 and 10,000 (100 queries x 5 repeats)
  python benchmark/benchmark.py --all     # Runs 1k, 10k, 50k, 100k, 500k (slow in pure Python)
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import tracemalloc
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algorithm.autocorrect import DictionaryEntry, search_naive, search_optimized


def load_tsv_dict(path: Path, limit: int) -> List[DictionaryEntry]:
    entries: List[DictionaryEntry] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            if len(entries) >= limit:
                break
            w, f, c = line.rstrip("\n").split("\t")
            entries.append(DictionaryEntry(word=w, frequency=int(f), length=len(w), category=c))
    return entries


def load_queries(path: Path) -> List[Tuple[str, str]]:
    out: List[Tuple[str, str]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            q, exp = line.rstrip("\n").split("\t")
            out.append((q, exp))
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--all", action="store_true", help="Run all sizes up to 500,000 in Python")
    args = parser.parse_args()

    sizes = [1000, 10000, 50000, 100000, 500000] if args.all else [1000, 10000]
    repeats = 5
    max_distance = 2
    top_k = 5

    dict_path = ROOT / "benchmark" / "datasets" / "dict_500k.tsv"
    query_path = ROOT / "benchmark" / "datasets" / "queries_100.tsv"
    out_path = ROOT / "benchmark" / "results_python.json"

    queries = load_queries(query_path)
    full_dict = load_tsv_dict(dict_path, max(sizes))
    results = []

    for size in sizes:
        sub_dict = full_dict[:size]
        print(f"\n=== Python Benchmark V={size:,} ({len(queries)} queries x {repeats} repeats) ===")
        naive_runs = []
        opt_runs = []
        naive_dp_calcs = 0
        opt_dp_calcs = 0
        elim_total = 0
        naive_cells = 0
        opt_cells = 0
        hits = 0
        correctable = 0
        no_match_ok = 0
        uncorrectable = 0
        identical = True

        # Measure peak auxiliary Python memory for a single query with tracemalloc
        sample_q = max((q for q, _ in queries), key=len)
        tracemalloc.start()
        search_naive(sample_q, sub_dict[:200], max_distance=max_distance, top_k=top_k)
        _, naive_peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        tracemalloc.start()
        search_optimized(sample_q, sub_dict[:200], max_distance=max_distance, top_k=top_k)
        _, opt_peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        for r in range(repeats):
            n_ms_sum = 0.0
            o_ms_sum = 0.0
            for q, expected in queries:
                nr = search_naive(q, sub_dict, max_distance=max_distance, top_k=top_k)
                orr = search_optimized(q, sub_dict, max_distance=max_distance, top_k=top_k)
                n_ms_sum += nr.latency_ms
                o_ms_sum += orr.latency_ms
                if r == 0:
                    naive_dp_calcs += nr.candidates_evaluated
                    opt_dp_calcs += orr.candidates_evaluated
                    elim_total += orr.candidates_eliminated
                    naive_cells += nr.dp_cells_computed
                    opt_cells += orr.dp_cells_computed
                    if nr.suggestions != orr.suggestions:
                        identical = False
                    if expected == "__NONE__":
                        uncorrectable += 1
                        if not orr.suggestions:
                            no_match_ok += 1
                    else:
                        correctable += 1
                        if any(s.word == expected for s in orr.suggestions):
                            hits += 1
            n_avg = n_ms_sum / len(queries)
            o_avg = o_ms_sum / len(queries)
            naive_runs.append(n_avg)
            opt_runs.append(o_avg)
            print(f"  repeat {r+1}/{repeats}: naive={n_avg:.2f} ms | opt={o_avg:.2f} ms | speedup={n_avg/o_avg:.2f}x")

        n_mean = statistics.mean(naive_runs)
        o_mean = statistics.mean(opt_runs)
        results.append({
            "dictionary_size": size,
            "naive_avg_latency_ms": round(n_mean, 2),
            "optimized_avg_latency_ms": round(o_mean, 2),
            "latency_reduction_pct": round((1 - o_mean / n_mean) * 100, 2),
            "speedup_x": round(n_mean / o_mean, 2),
            "naive_total_dp_calculations": naive_dp_calcs,
            "optimized_total_dp_calculations": opt_dp_calcs,
            "candidates_eliminated": elim_total,
            "elimination_pct": round(elim_total * 100 / naive_dp_calcs, 2),
            "naive_dp_cells": naive_cells,
            "optimized_dp_cells": opt_cells,
            "dp_cells_saved_pct": round((1 - opt_cells / naive_cells) * 100, 2),
            "naive_tracemalloc_peak_mb": round(naive_peak_bytes / (1024 * 1024), 5),
            "optimized_tracemalloc_peak_mb": round(opt_peak_bytes / (1024 * 1024), 5),
            "precision_at_5_pct": round(hits * 100 / (len(queries) * top_k), 2),
            "precision_denominator": len(queries) * top_k,
            "top5_hit_rate_pct": round(hits * 100 / correctable, 2) if correctable else 0.0,
            "no_match_accuracy_pct": round(no_match_ok * 100 / uncorrectable, 2),
            "identical_outputs": identical,
        })

    payload = {
        "runtime": f"Python {sys.version.split()[0]} (matches live API server)",
        "max_distance": max_distance,
        "queries_per_size": len(queries),
        "repeats": repeats,
        "results": results,
    }
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"\nSaved Python benchmark results -> {out_path}")


if __name__ == "__main__":
    main()
