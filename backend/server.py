"""
ShopSmart AutoCorrect REST API + Static Web Server (Zero External Dependencies)
Team 7 | BZ Project | Story: E-commerce Product Search (Amazon / Flipkart)

Run:
    python backend/server.py
Open:
    http://localhost:8000
"""

from __future__ import annotations

import json
import mimetypes
import os
import sys
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, List
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from algorithm.autocorrect import (
    DictionaryEntry,
    build_entries,
    dp_matrix_trace,
    levenshtein_rolling_rows,
    search_naive,
    search_optimized,
    search_phrase_optimized,
)

DATA_DIR = ROOT / "data"
FRONTEND_DIR = ROOT / "frontend"
BENCH_DIR = ROOT / "benchmark"


def load_data() -> tuple[List[Dict], List[DictionaryEntry], List[DictionaryEntry]]:
    catalog_path = DATA_DIR / "catalog.json"
    dict_path = DATA_DIR / "dictionary.json"
    search_dict_path = DATA_DIR / "search_dictionary.json"
    if not catalog_path.exists() or not dict_path.exists() or not search_dict_path.exists():
        raise FileNotFoundError(
            "Missing generated catalog or dictionary data. Run: python data/catalog_generator.py"
        )
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    raw_dict = json.loads(dict_path.read_text(encoding="utf-8"))
    raw_search_dict = json.loads(search_dict_path.read_text(encoding="utf-8"))
    entries = build_entries(raw_dict)
    search_entries = build_entries(raw_search_dict)
    return catalog, entries, search_entries


CATALOG, DICTIONARY, SEARCH_DICTIONARY = load_data()
LENGTH_HISTOGRAM = dict(sorted(Counter(e.length for e in DICTIONARY).items()))


def match_products(query: str, category: str = "") -> List[Dict]:
    """Whole-token product retrieval matching name, brand, category, or tags."""
    import re
    q = query.strip().lower()
    cat = category.strip().lower()
    tokens = [t for t in re.findall(r"[a-z0-9]+", q) if t]
    scored = []
    for p in CATALOG:
        if cat and cat != "all" and p["category"].lower() != cat:
            continue
        if not tokens:
            scored.append((1, p["reviews"], p))
            continue
        hay_words = set(
            re.findall(
                r"[a-z0-9]+",
                " ".join([p["name"].lower(), p["brand"].lower(), p["category"].lower(), " ".join(p["tags"])]),
            )
        )
        hits = sum(1 for t in tokens if t in hay_words)
        if hits > 0:
            bonus = 3 if p["brand"].lower() in tokens else 0
            bonus += 2 if hits == len(tokens) else 0
            scored.append((hits * 10 + bonus, p["reviews"], p))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return [item[2] for item in scored]


def build_exercise_payload() -> Dict:
    """Compute PDF examples and the 'recieve' exercise live using our algorithm."""
    ex1_dict = build_entries({"amazon": 950, "amazing": 700, "amaze": 300, "flipkart": 800})
    ex2_dict = build_entries({"bat": 100, "car": 500, "cart": 200, "dog": 900})
    rec_raw = {"receive": 900, "relieve": 500, "receiver": 400, "recipe": 300, "review": 200}
    rec_dict = build_entries(rec_raw)

    distances = {w: levenshtein_rolling_rows("recieve", w)[0] for w in rec_raw}
    return {
        "exercise_recieve": {
            "query": "recieve",
            "dictionary": rec_raw,
            "exact_distances": distances,
            "max_distance_2": search_optimized("recieve", rec_dict, max_distance=2).to_dict(),
            "max_distance_1": search_optimized("recieve", rec_dict, max_distance=1).to_dict(),
            "insight": (
                "Under standard Levenshtein (insertion/deletion/substitution = 1), "
                "swapping adjacent letters 'ie' -> 'ei' costs 2 (two substitutions), "
                "so 'relieve' (distance 1) outranks the intended 'receive' (distance 2). "
                "Damerau-Levenshtein fixes this by treating adjacent transposition as cost 1."
            ),
        },
        "sample_example_1": {
            "query": "amazom",
            "max_distance": 2,
            "result": search_optimized("amazom", ex1_dict, max_distance=2).to_dict(),
            "note": "Exact DP gives dist('amazom','amazon')=1 and dist('amazom','amaze')=2 (o->e, delete m), so both qualify within T=2.",
        },
        "sample_example_2": {
            "query": "cat",
            "max_distance": 2,
            "result": search_optimized("cat", ex2_dict, max_distance=2).to_dict(),
            "note": "Exact DP gives dist('cat','car')=1, dist('cat','cart')=1 (insert 'r'), dist('cat','bat')=1; ranked by frequency DESC: car (500), cart (200), bat (100).",
        },
    }


def load_json_if_exists(path: Path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


class AutoCorrectHandler(BaseHTTPRequestHandler):
    server_version = "ShopSmartAutoCorrect/1.0"

    def log_message(self, format: str, *args) -> None:
        # Keep console logs clean and readable during demo
        if self.path.startswith("/api/"):
            sys.stdout.write(f"[API] {self.address_string()} - {format % args}\n")

    def _send_json(self, payload: Dict, status: int = 200) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        if not path.exists() or not path.is_file():
            self._send_json({"error": "Not found"}, status=404)
            return
        mime, _ = mimetypes.guess_type(str(path))
        content = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(content)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        def param(name: str, default: str = "") -> str:
            return qs.get(name, [default])[0]

        def int_param(name: str, default: int, lo: int = 0, hi: int | None = None) -> int:
            try:
                val = int(param(name, str(default)))
                return max(lo, min(hi, val)) if hi is not None else max(lo, val)
            except ValueError:
                return default

        # --- API Endpoints ---
        if path == "/api/health":
            return self._send_json({
                "status": "ok",
                "team": "Team 7 — BZ Project",
                "members": [
                    "Yashwanthi Nagapuri (25315A6709)",
                    "Kadipikonda Anusha (24311A05GV)",
                    "N Nikhil (24311A05EA)",
                ],
                "story": "E-commerce Product Search (Amazon / Flipkart)",
                "dictionary_size": len(DICTIONARY),
                "search_dictionary_size": len(SEARCH_DICTIONARY),
                "catalog_size": len(CATALOG),
            })

        if path == "/api/dictionary/stats":
            categories = Counter(e.category for e in DICTIONARY)
            return self._send_json({
                "total_words": len(DICTIONARY),
                "length_histogram": LENGTH_HISTOGRAM,
                "categories": dict(categories),
                "sample_words": [
                    {"word": e.word, "frequency": e.frequency, "length": e.length, "category": e.category}
                    for e in DICTIONARY[:20]
                ],
            })

        if path == "/api/products":
            q = param("q", "")
            category = param("category", "all")
            products = match_products(q, category)
            categories = sorted({p["category"] for p in CATALOG})
            return self._send_json({
                "query": q,
                "category": category,
                "categories": categories,
                "count": len(products),
                "products": products,
            })

        if path == "/api/search":
            q = param("q", "")
            max_dist = int_param("maxDistance", 2, lo=0)
            top_k = int_param("topK", 5, lo=1, hi=20)
            category = param("category", "all")

            correction = search_phrase_optimized(q, SEARCH_DICTIONARY, max_distance=max_dist, top_k=top_k)
            # Retrieve products STRICTLY for the user's original query (NO silent auto-correct!)
            exact_products = match_products(q, category) if q.strip() else match_products("", category)

            did_you_mean = correction.get("did_you_mean_phrase")
            suggested_products = match_products(did_you_mean, category) if did_you_mean else []

            return self._send_json({
                "query": q,
                "max_distance": max_dist,
                "did_you_mean": did_you_mean,
                "exact_match": correction.get("exact_match", False),
                "correction": correction,
                "products": exact_products,
                "product_count": len(exact_products),
                "suggested_products_count": len(suggested_products),
                "suggested_products_preview": suggested_products[:6],
                "categories": sorted({p["category"] for p in CATALOG}),
            })

        if path == "/api/compare":
            q = param("q", "smartphome").strip()
            # Compare on the first token if multi-word so Naive vs Optimized is apples-to-apples
            first_token = q.split()[0] if q.split() else ""
            max_dist = int_param("maxDistance", 2, lo=0)
            top_k = int_param("topK", 5, lo=1, hi=20)

            naive_res = search_naive(first_token, SEARCH_DICTIONARY, max_distance=max_dist, top_k=top_k)
            opt_res = search_optimized(first_token, SEARCH_DICTIONARY, max_distance=max_dist, top_k=top_k)

            speedup = (naive_res.latency_ms / opt_res.latency_ms) if opt_res.latency_ms > 0 else 0.0
            dp_reduction_pct = (
                (1.0 - opt_res.dp_cells_computed / naive_res.dp_cells_computed) * 100.0
                if naive_res.dp_cells_computed > 0
                else 0.0
            )
            mem_reduction_pct = (
                (1.0 - opt_res.peak_aux_cells / naive_res.peak_aux_cells) * 100.0
                if naive_res.peak_aux_cells > 0
                else 0.0
            )
            identical_output = naive_res.suggestions == opt_res.suggestions

            return self._send_json({
                "query": first_token,
                "original_input": q,
                "max_distance": max_dist,
                "dictionary_size": len(SEARCH_DICTIONARY),
                "identical_output": identical_output,
                "speedup_x": round(speedup, 2),
                "dp_cells_saved_pct": round(dp_reduction_pct, 2),
                "memory_saved_pct": round(mem_reduction_pct, 2),
                "naive": naive_res.to_dict(),
                "optimized": opt_res.to_dict(),
            })

        if path == "/api/trace":
            a = param("a", "amazom")[:20]
            b = param("b", "amazon")[:20]
            return self._send_json(dp_matrix_trace(a, b))

        if path == "/api/exercise":
            return self._send_json(build_exercise_payload())

        if path == "/api/benchmark":
            java_res = load_json_if_exists(BENCH_DIR / "results_java.json")
            py_res = load_json_if_exists(BENCH_DIR / "results_python.json")
            return self._send_json({
                "java_full_benchmark": java_res,
                "python_api_benchmark": py_res,
            })

        # Serve benchmark chart PNGs if requested
        if path.startswith("/charts/"):
            filename = Path(path).name
            target = (BENCH_DIR / filename).resolve()
            if target.parent == BENCH_DIR.resolve():
                return self._send_file(target)

        # --- Static Frontend ---
        if path == "/" or path == "":
            return self._send_file(FRONTEND_DIR / "index.html")
        safe_path = (FRONTEND_DIR / path.lstrip("/")).resolve()
        if str(safe_path).startswith(str(FRONTEND_DIR.resolve())) and safe_path.is_file():
            return self._send_file(safe_path)

        return self._send_file(FRONTEND_DIR / "index.html")


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, port), AutoCorrectHandler)
    print(f"ShopSmart AutoCorrect API running at http://localhost:{port}")
    print(f"Loaded {len(DICTIONARY):,} dictionary terms & {len(CATALOG)} e-commerce products.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
        server.server_close()


if __name__ == "__main__":
    main()
