# ShopSmart AutoCorrect — E-Commerce Spelling-Correction Engine

**BZ Project • Team 7 • Problem Statement: AutoCorrect**  
**Story:** E-commerce Product Search (**Amazon / Flipkart**)

| Roll Number | Name | Role |
|---|---|---|
| `25315A6709` | **Yashwanthi Nagapuri** | Benchmarking & Results |
| `24311A05GV` | **Kadipikonda Anusha** | GitHub Documentation & Frontend Development |
| `24311A05EA` | **N Nikhil** | Data Generation & Core Algorithm |

> **Honest Scope Note:** Production search engines like Amazon and Flipkart combine edit distance with query logs, language models, phonetic matching, keyboard proximity, and personalization. This project is a **faithful, measurable model of the Levenshtein Edit-Distance DP mechanism** with length-based candidate filtering and rolling-row space optimization — not a claim to reproduce any company's exact production stack.

The live demo catalog contains **140 sample products across eight categories**. Product prices, ratings, and review counts are illustrative demo data, not current marketplace listings. Live spelling suggestions use a separate **454-term product vocabulary** derived from catalog names, brands, categories, and tags. The general **10,000-word dictionary** is used for dictionary statistics; benchmark datasets are stored separately.

---

## 1. Problem Statement

When shoppers mistype a brand or product query (e.g., `"amazom"`, `"smartphome"`, `"wireles headfones"`), naive keyword retrieval returns zero results. This engine:
1. Accepts a user's search query and a user-entered non-negative integer edit-distance threshold `T` (default `T = 2`; no fixed 1/2/3 choice list).
2. Identifies valid dictionary candidates and computes their **Levenshtein edit distance**.
3. Ranks matches by **edit distance ASC**, breaking ties by **word frequency DESC** (and alphabetically for determinism).
4. Displays a clickable **"Did you mean?"** suggestion without silently changing the user's search. Product results initially match the exact query. After a search, the Naive vs Optimized panel automatically compares the typed word with its top-ranked correction; selecting a different suggestion updates the comparison and searches for that selected term.

The checked-in benchmark results report identical top-5 outputs for the Naive and Optimized approaches at every tested dictionary size, up to **500,000 words**.

---

## 2. Chosen Algorithm & Why It Beats the Naive Approach

### System Architecture
![ShopSmart AutoCorrect Architecture](docs/architecture_diagram.png)

### Naive vs Optimized
- **Naive (`search_naive`):** Evaluates a full `(M + 1) × (L + 1)` 2D DP matrix against **every** word in the dictionary — even when `|len(w) - len(q)| > T`, where a valid correction is mathematically impossible.
- **Optimized (`search_optimized`):**
  1. **Length-based candidate filtering:** Before running DP, reject any word `w` where `|len(w) - len(q)| > T`. Every unit of length difference requires at least one insertion or deletion, so no word outside `[M - T, M + T]` can ever have edit distance `≤ T`.
  2. **Rolling-row DP:** Swap operands so row width is `min(M, L) + 1` and keep only **two rows** (`prev` and `curr`). Each DP cell only reads left, up, and diagonal-up — previous rows are never needed again.

### DP Recurrence
For prefixes `a[0..i-1]` and `b[0..j-1]`:
- Base cases: `dp[i][0] = i` (delete `i` chars), `dp[0][j] = j` (insert `j` chars)
- If `a[i-1] == b[j-1]`: `dp[i][j] = dp[i-1][j-1]`
- Otherwise: `dp[i][j] = 1 + min(dp[i-1][j] /* delete */, dp[i][j-1] /* insert */, dp[i-1][j-1] /* substitute */)`

---

## 3. Time & Space Complexity

Let `M` = query length, `L` = average dictionary word length, `V` = dictionary size, `T` = max permitted edit distance.

| Operation | Naive: Full Dictionary DP | Optimized: Filtered + Rolling-Row DP |
|---|---|---|
| Candidate filtering | `O(V)` | `O(V)` |
| Distance per candidate | `O(M × L)` | `O(M × L)` worst case |
| Total search | `O(V × M × L)` | `O(V × M × L)` worst case (much faster in practice) |
| DP auxiliary space | `O(M × L)` | `O(min(M, L))` with two rolling rows |
| Dictionary storage | `O(V × L)` | `O(V × L)` |

---

## 4. Benchmark Results (Mandatory: 1,000 to 500,000 Words)

Both approaches ran on the **exact same generated dictionary** (`benchmark/datasets/dict_500k.tsv` — mixed common English words, e-commerce brands/products, and technical terms spanning lengths `2–28`) and the **exact same 100 queries** (`benchmark/datasets/queries_100.tsv` — 88 random insertion/deletion/substitution typos + 12 uncorrectable gibberish queries), **repeated 5 times per size** (`T = 2`, Top-5).

### Full Single-Threaded Benchmark — Java (`benchmark/BenchmarkRunner.java`)

Latest measured run on Java 25.0.1. Latency is average milliseconds per query,
averaged across five runs of the same 100 queries. Auxiliary memory is an
estimated per-query DP workspace peak, not total JVM heap usage. The JSON and
CSV also contain the exact peak DP cell counts; the estimated byte values use
documented JVM array-size assumptions. **Standard Precision@5** uses a fixed
denominator of five for every query: the expected word is the sole relevant
result for correctable queries; `__NONE__` queries have zero relevant results.
Thus, `Precision@5 = relevant results in top five / 5`, averaged over all
queries including uncorrectable ones. The separate `top5_hit_rate_pct` reports
the expected-word hit rate over correctable queries only.

| Dictionary Size (`V`) | Naive Avg (ms/query) | Optimized Avg (ms/query) | Naive DP Calls (100q) | Optimized DP Calls (100q) | Candidates Eliminated | Peak DP Workspace (Naive → Optimized, bytes) | Precision@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| **1,000** | 1.27 | **0.33** | 100,000 | 41,290 | 58,710 (58.71%) | 1,784 → 168 (90.58% saved) | **17.60%** |
| **10,000** | 7.91 | **1.22** | 1,000,000 | 365,549 | 634,451 (63.45%) | 1,920 → 168 (91.25% saved) | **17.60%** |
| **50,000** | 28.01 | **4.30** | 5,000,000 | 1,689,663 | 3,310,337 (66.21%) | 1,988 → 168 (91.55% saved) | **17.60%** |
| **100,000** | 53.79 | **7.59** | 10,000,000 | 2,962,818 | 7,037,182 (70.37%) | 1,988 → 168 (91.55% saved) | **17.60%** |
| **500,000** | 352.93 | **35.45** | 50,000,000 | 8,180,007 | **41,819,993 (83.64%)** | 2,124 → 168 (92.09% saved) | **17.60%** |

Expected-word hit rate among the 88 correctable queries is **100.0%** for both
approaches at every size. This hit rate is reported separately from standard
Precision@5; it is not labeled as Precision@5.

*Output equivalence check: `identical_outputs = true` at every single dictionary size (1k, 10k, 50k, 100k, 500k).*

### Python Runtime Benchmark (`benchmark/benchmark.py`)

| Dictionary Size (`V`) | Naive Avg (ms) | Opt Avg (ms) | Speedup | Latency Reduction | Eliminated | Naive `tracemalloc` Peak | Opt `tracemalloc` Peak | Precision@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1,000** | 14.26 ms | **4.75 ms** | **3.00×** | 66.70% | 58.71% | 0.00487 MB | **0.00247 MB** | **17.60%** |
| **10,000** | 261.67 ms | **82.80 ms** | **3.16×** | 68.36% | 63.45% | 0.00375 MB | **0.00237 MB** | **17.60%** |

> **Why two benchmark files?** The live API is implemented in zero-dependency Python. Running the 500,000-word naive benchmark over 100 queries for five repetitions is substantially slower in pure Python, so the single-threaded Java runner uses the **same dataset files** to measure all required sizes. The checked-in Python results capture a Python 3.11.9 run.

The checked-in Python results record Python **3.11.9** and cover 1,000 and 10,000 words. The Python script defaults to those two sizes; use `--all` to run all five (the 500,000-word naive run is substantially slower). Its `tracemalloc` peak is measured for one longest query against the first 200 dictionary entries, so it is not directly comparable to Java's estimated per-query DP-workspace memory.

### Benchmark Graphs

![Query Latency and DP Calculations](benchmark/benchmark_chart.png)

![Memory Efficiency and Precision@5](benchmark/memory_precision_chart.png)

### One-Slide Expo Summary
![One-Slide Expo Presentation](docs/one_slide.png)

---

## 5. Worked-Out Exercise & Tested Trade-Offs

### PDF Exercise: `query = "recieve"`
Dictionary: `receive (900)`, `relieve (500)`, `receiver (400)`, `recipe (300)`, `review (200)`.
Standard Levenshtein distances (ins/del/sub = 1; transposition = 2):
- `relieve` → **1** (`c → l`)
- `receive` → **2** (`i → e`, `e → i`)
- `recipe` → **2** (`e → p`, delete `v`)
- `receiver` → **3** (`i → e`, `e → i`, insert `r`)
- `review` → **3** (`c → v`, `v → w`, delete `e`)

Results:
- **`maxDistance = 2`:** `relieve (1)`, `receive (2)`, `recipe (2)`
- **`maxDistance = 1`:** `relieve (1)` only (intended word `receive` is dropped!)

### Key Trade-Offs We Actually Tested
1. **Standard Levenshtein vs Transposition Typos (`"recieve"`):** Plain Levenshtein penalizes swapping two adjacent letters as cost **2**, causing `"relieve"` (distance 1) to outrank the intended `"receive"` (distance 2) even though `receive` has nearly double the frequency (`900` vs `500`). Production systems address this using **Damerau-Levenshtein** (transposition cost 1) or keyboard-proximity weighting.
2. **Length-Filter Pruning Depends on Length Spread:** On our 10k API dictionary, `"smartphome"` (length 10) sits near the cluster of generated compound words, eliminating `39.93%` of candidates. On the full 500k dictionary with more diverse compound lengths, elimination climbs to **`83.64%`**.
3. **Worst-Case Time Unchanged:** If every word in a dictionary happens to have length in `[M - T, M + T]`, length filtering discards 0 words and time remains `O(V × M × L)`. Scaling further requires **length-bucketed arrays** (`dictByLength[len]`), **BK-Trees**, or **SymSpell**.
4. **No Silent Auto-Correction:** Automatically rewriting queries breaks rare brands/model names not yet in the dictionary. Keeping the user's exact query and offering a clickable `"Did you mean?"` banner preserves trust.

---

## 6. Setup & Run Locally (Zero External Dependencies!)

Requires **Python 3.10+** to run the app and tests. **JDK 17+** is optional for the full Java benchmark and chart generation. No third-party Python packages are required.

```powershell
# Run the algorithm tests and product-vocabulary test
python -m unittest algorithm/test_autocorrect.py -v
python -m unittest data/test_catalog_generator.py -v

# Optional: regenerate the catalog, dictionaries, and shared benchmark datasets.
# This rewrites the generated data files under data/ and benchmark/datasets/.
python data/catalog_generator.py

# Start the API and web UI
python backend/server.py
# Open http://localhost:8000 in your browser!
```

To re-run the full Java benchmark and regenerate the summary charts:
```powershell
# Full-size Java benchmark (all five sizes, 100 queries x 5 repeats)
javac benchmark\BenchmarkRunner.java
java -cp benchmark BenchmarkRunner

# Python benchmark (1k and 10k by default; add --all to include all five sizes)
python benchmark/benchmark.py

# Regenerate the summary charts, architecture diagram, and one-slide image
javac -encoding UTF-8 benchmark/ChartGenerator.java
java "-Djava.awt.headless=true" -cp benchmark ChartGenerator
```

`BenchmarkRunner.java` writes `benchmark/results_java.json` and a per-query
`benchmark/benchmark_report.csv`. The JSON contains all five repetitions and
each query's timing; the CSV has one row per query, approach, and repetition.
Timing includes dictionary scanning, distance calculation, candidate collection,
and ranking, but excludes dataset loading and JIT warmup. Its auxiliary-memory
metric is an explicit estimate of peak Levenshtein DP workspace (not total JVM
heap usage), using the documented Java array-size assumptions in the JSON.
The two benchmark charts displayed in the app are generated from the Java results
and saved as `benchmark/benchmark_chart.png` and
`benchmark/memory_precision_chart.png`.

### API Endpoints
- `GET /api/health` — Server status, Team 7 info, dictionary & catalog counts
- `GET /api/products?q=phone&category=Mobiles` — Catalog browsing and product filtering
- `GET /api/search?q=wireles+headfones&maxDistance=2&topK=5` — Product search + non-destructive `"Did you mean?"`; `maxDistance` accepts any non-negative integer
- `GET /api/compare?q=smartphome&maxDistance=2` — Side-by-side Naive vs Optimized metrics on the product vocabulary
- `GET /api/trace?a=amazom&b=amazon` — Full DP matrix + optimal edit operations + memory comparison
- `GET /api/exercise` — Live computed PDF examples & `"recieve"` exercise
- `GET /api/benchmark` — Measured `results_java.json` & `results_python.json`
- `GET /api/dictionary/stats` — Length distribution histogram & category breakdown

---

## 7. Deployment

- **Vercel:** `vercel.json` routes the frontend and chart assets, while the Python handlers in `api/` expose the existing backend endpoints as Vercel Functions. Import the GitHub repository into Vercel with the repository root as the project root; no separate build command or third-party Python package is required.
- After importing, deploy the `main` branch. Verify the deployment at `/api/health`, then open the root URL to test product search, comparison, and benchmarks. Pushes to the connected branch trigger new deployments.
- **Git Commit History:** Follow [docs/GIT_COMMIT_PLAN.md](docs/GIT_COMMIT_PLAN.md) for clean milestone-by-milestone commits.

---

## 8. Resume Bullet (Filled with Measured Numbers)

> Developed **ShopSmart AutoCorrect**, an e-commerce spelling-correction engine using Levenshtein DP, length-based candidate filtering, and rolling-row optimization; benchmarked dictionaries up to **500,000 words**, where the optimized approach averaged **35.45 ms/query** versus **352.93 ms/query** for naive search (**9.96× faster**), eliminated **83.64%** of candidate DP calculations, and reduced estimated peak DP workspace by **92.09%**.

---

## 9. Presentation & Interview Prep Kit
- **1-Slide Summary (PNG):** [docs/one_slide.png](docs/one_slide.png)
- **10-Minute Expo Script (All 3 Members):** [docs/PRESENTATION_SCRIPT.md](docs/PRESENTATION_SCRIPT.md)
- **Interview Q&A + Deep Follow-Ups:** [docs/INTERVIEW_QA.md](docs/INTERVIEW_QA.md)
- **Demo Backup Reminder:** Record a 2-minute screen capture of searching `"wireles headfones"`, clicking `"Did you mean?"`, running the Naive vs Optimized live race, and viewing the Benchmark tab before the expo in case the live deploy link fails.
