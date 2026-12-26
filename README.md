# ShopSmart AutoCorrect — E-Commerce Spelling-Correction Engine

**BZ Project • Team 7 • Problem Statement: AutoCorrect**  
**Story:** E-commerce Product Search (**Amazon / Flipkart**)

| Roll Number | Name | Role |  
|---|---|---|
| `25315A6709` | **Yashwanthi Nagapuri** | STAR Pitch, Core Algorithm & Testing |
| `24311A05GV` | **Kadipikonda Anusha** | Live Demo, API Integration & ShopSmart UI |
| `24311A05EA` | **N Nikhil** | Benchmarking, Charts & Complexity / Q&A |

> **Honest Scope Note:** Production search engines like Amazon and Flipkart combine edit distance with query logs, language models, phonetic matching, keyboard proximity, and personalization. This project is a **faithful, measurable model of the Levenshtein Edit-Distance DP mechanism** with length-based candidate filtering and rolling-row space optimization — not a claim to reproduce any company's exact production stack.

---

## 1. Problem Statement

When shoppers mistype a brand or product query (e.g., `"amazom"`, `"smartphome"`, `"wireles headfones"`), naive keyword retrieval returns zero results. This engine:
1. Accepts a user's search query and edit-distance threshold `T` (default `T = 2`).
2. Identifies valid dictionary candidates and computes their **Levenshtein edit distance**.
3. Ranks matches by **edit distance ASC**, breaking ties by **word frequency DESC** (and alphabetically for determinism).
4. Displays a clickable **"Did you mean?"** suggestion **without silently auto-correcting** the user's query — exact product retrieval runs strictly on what the user typed unless they click the suggestion.

We implement **two approaches side by side** and verify that both produce **100% identical top-5 outputs** across all unit tests and dictionary sizes up to **500,000 words**.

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

### Full Single-Threaded Benchmark — JDK 17 (`benchmark/BenchmarkRunner.java`)

| Dictionary Size (`V`) | Naive Avg (ms) | Opt Avg (ms) | Speedup | Latency Reduction | Naive DP Calls (100q) | Opt DP Calls (100q) | Candidates Eliminated | Aux Buffer Saved (Single) | Total Alloc/Query (Naive → Opt) | Precision@5 | Uncorrectable Rejected |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1,000** | 0.87 ms | **0.17 ms** | **5.26×** | 80.97% | 100,000 | 41,290 | 58,710 (58.71%) | 89.81% | 0.41 → 0.04 MB (91.3%) | **100.0%** | **100.0%** (12/12) |
| **10,000** | 5.88 ms | **1.04 ms** | **5.65×** | 82.30% | 1,000,000 | 365,549 | 634,451 (63.45%) | 90.58% | 4.75 → 0.35 MB (92.7%) | **100.0%** | **100.0%** (12/12) |
| **50,000** | 28.46 ms | **4.73 ms** | **6.02×** | 83.40% | 5,000,000 | 1,689,663 | 3,310,337 (66.21%) | 90.93% | 24.52 → 1.64 MB (93.3%) | **100.0%** | **100.0%** (12/12) |
| **100,000** | 57.61 ms | **8.82 ms** | **6.53×** | 84.69% | 10,000,000 | 2,962,818 | 7,037,182 (70.37%) | 90.93% | 50.72 → 2.94 MB (94.2%) | **100.0%** | **100.0%** (12/12) |
| **500,000** | 332.78 ms | **36.04 ms** | **9.23×** | **89.17%** | 50,000,000 | 8,180,007 | **41,819,993 (83.64%)** | **91.55%** | 280.08 → 9.16 MB (96.7%) | **100.0%** | **100.0%** (12/12) |

*Output equivalence check: `identical_outputs = true` at every single dictionary size (1k, 10k, 50k, 100k, 500k).*

### Matching Live API Runtime Benchmark — Python 3.13 (`benchmark/benchmark.py`)

| Dictionary Size (`V`) | Naive Avg (ms) | Opt Avg (ms) | Speedup | Latency Reduction | Eliminated | Naive `tracemalloc` Peak | Opt `tracemalloc` Peak | Precision@5 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1,000** | 10.38 ms | **3.51 ms** | **2.95×** | 66.13% | 58.71% | 0.00475 MB | **0.00240 MB** | **100.0%** |
| **10,000** | 125.11 ms | **39.37 ms** | **3.18×** | 68.53% | 63.45% | 0.00363 MB | **0.00228 MB** | **100.0%** |

> **Why two benchmark files?** Our live API server is written in zero-dependency Python 3.13 so every line is easy to read, explain, and deploy. Because executing 250M naive DP evaluations at `V = 500,000` (100 queries × 5 repeats) takes ~55 minutes in pure Python, we also implemented the identical algorithm single-threaded in JDK 17 (`benchmark/BenchmarkRunner.java`) sharing the **exact same dataset files** so every required size up to 500,000 words is genuinely measured.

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

Requires only **Python 3.10+** (JDK 17 optional to re-run the full 500k benchmark or regenerate PNG charts).

```powershell
# 1. Run core algorithm unit tests (includes Sample 1, Sample 2, Exercise, edge cases)
python -m unittest algorithm/test_autocorrect.py -v

# 2. (Optional) Regenerate catalog, 10k API dictionary, and shared 500k benchmark dataset
python data/catalog_generator.py

# 3. Start the ShopSmart API + Web UI
python backend/server.py
# Open http://localhost:8000 in your browser!
```

To re-run the benchmarks and regenerate PNG charts:
```powershell
# Python API runtime benchmark (1k & 10k, 100q x 5 repeats)
python benchmark/benchmark.py

# Full 1k / 10k / 50k / 100k / 500k single-threaded benchmark (JDK 17)
javac benchmark/BenchmarkRunner.java
java -cp benchmark BenchmarkRunner

# Regenerate all PNG charts, architecture diagram, and 1-slide deck
javac -encoding UTF-8 benchmark/ChartGenerator.java
java "-Djava.awt.headless=true" -cp benchmark ChartGenerator
```

### API Endpoints
- `GET /api/health` — Server status, Team 7 info, dictionary & catalog counts
- `GET /api/search?q=wireles+headfones&maxDistance=2&topK=5` — Product search + non-destructive `"Did you mean?"`
- `GET /api/compare?q=smartphome&maxDistance=2` — Live side-by-side Naive vs Optimized race
- `GET /api/trace?a=amazom&b=amazon` — Full DP matrix + optimal edit operations + memory comparison
- `GET /api/exercise` — Live computed PDF examples & `"recieve"` exercise
- `GET /api/benchmark` — Measured `results_java.json` & `results_python.json`
- `GET /api/dictionary/stats` — Length distribution histogram & category breakdown

---

## 7. Deployment

- **Render (Recommended Free Tier):** Connect GitHub repo → Render auto-detects `render.yaml` and serves BOTH API and UI from one URL (`python backend/server.py`).
- **Railway:** Uses `Procfile` (`web: python backend/server.py`).
- **Git Commit History:** Follow [docs/GIT_COMMIT_PLAN.md](docs/GIT_COMMIT_PLAN.md) for clean milestone-by-milestone commits.

---

## 8. Resume Bullet (Filled with Measured Numbers)

> Developed **ShopSmart AutoCorrect**, an e-commerce spelling-correction engine using Levenshtein Edit-Distance DP with length-based candidate filtering and rolling-row optimization, processing a dictionary of **500,000 words** and reducing average query latency by **89.17%** (**9.23× faster**, from 332.78 ms to 36.04 ms) while eliminating **83.64%** of DP calculations and cutting per-call auxiliary buffer memory by **91.55%**.

---

## 9. Presentation & Interview Prep Kit
- **1-Slide Summary (PNG):** [docs/one_slide.png](docs/one_slide.png)
- **10-Minute Expo Script (All 3 Members):** [docs/PRESENTATION_SCRIPT.md](docs/PRESENTATION_SCRIPT.md)
- **Interview Q&A + Deep Follow-Ups:** [docs/INTERVIEW_QA.md](docs/INTERVIEW_QA.md)
- **Demo Backup Reminder:** Record a 2-minute screen capture of searching `"wireles headfones"`, clicking `"Did you mean?"`, running the Naive vs Optimized live race, and viewing the Benchmark tab before the expo in case the live deploy link fails.
