# ShopSmart AutoCorrect — E-Commerce Spelling-Correction Engine

**BZ Project • Team 7 • Problem Statement: AutoCorrect**  
**Application Story:** E-commerce Product Search (**Amazon / Flipkart**)

---

## 1. Project Introduction

**ShopSmart AutoCorrect** is a zero-dependency web application and benchmarking suite that models how e-commerce search engines suggest spelling corrections for mistyped product and brand queries.

When shoppers type queries such as `"amazom"`, `"smartphome"`, or `"wireles headfones"`, strict keyword matching fails to find relevant products. This project computes candidate corrections using **Levenshtein Edit-Distance Dynamic Programming (DP)**, compares a **Naive** full-dictionary scan against an **Optimized** length-filtered rolling-row implementation, and presents non-destructive **"Did you mean?"** suggestions alongside a catalog of 140 sample products.

**Honest Scope Note:** Production search engines like Amazon and Flipkart combine edit distance with query logs, language models, phonetic matching, keyboard-proximity weights, and personalization. This project does **not** reproduce a commercial search stack; it is a faithful, measurable implementation of Levenshtein edit-distance DP with length-based filtering, rolling-row space optimization, and frequency-based ranking.

---

## 2. Problem Statement

Given a user's search query $q$, a weighted dictionary $D$ of valid terms, and a non-negative integer edit-distance threshold $T$ (default $T = 2$):

1. Identify all dictionary words $w \in D$ whose standard Levenshtein edit distance from $q$ satisfies $d(q, w) \le T$.
2. Rank matching candidates by **edit distance ascending**, breaking ties by **word frequency descending**, and then **alphabetically ascending** for deterministic output.
3. Return the top-$k$ suggestions (default $k = 5$) and, when $q$ is not already an exact dictionary match, display a clickable **"Did you mean?"** prompt **without silently altering the user's original query**.
4. Implement both a **Naive** approach and an **Optimized** approach side by side, verifying that both return identical top-5 suggestions across unit tests and all tested benchmark sizes up to **500,000 words**.

---

## 3. Project Objectives and Scope

### What the Project Implements
- **Core AutoCorrect algorithms** in [algorithm/autocorrect.py](algorithm/autocorrect.py):
  - `search_naive`: full-dictionary scan with a full $(M + 1) \times (L + 1)$ DP matrix.
  - `search_optimized`: length-based candidate filtering followed by two-row rolling DP.
  - `search_phrase_optimized`: token-by-token correction for multi-word queries (e.g., `"wireles headfones"` → `"wireless headphones"`).
  - `dp_matrix_trace`: full DP matrix and optimal edit-operation backtracking for the interactive visualizer.
- **Zero-dependency REST API and static web server** in [backend/server.py](backend/server.py) serving both the API and frontend from a single origin.
- **Interactive 4-tab web UI** ([frontend/index.html](frontend/index.html), [frontend/app.js](frontend/app.js), [frontend/styles.css](frontend/styles.css)):
  - **Product Search:** non-destructive *"Did you mean?"* banner, ranked suggestions dropdown, category filter, telemetry strip, and illustrative product grid.
  - **Naive vs Optimized:** automatic side-by-side comparison between the typed query and the selected correction, plus an interactive DP matrix tracer.
  - **Benchmark (1k–500k):** headline KPIs, summary charts, and full Java/Python benchmark tables loaded from checked-in JSON reports.
  - **DP Exercise & Distribution:** live-computed PDF examples (`"amazom"`, `"cat"`, `"recieve"`) and a dictionary word-length histogram.
- **Deterministic data generator** in [data/catalog_generator.py](data/catalog_generator.py) and **benchmarking suites** in Java ([benchmark/BenchmarkRunner.java](benchmark/BenchmarkRunner.java)) and Python ([benchmark/benchmark.py](benchmark/benchmark.py)).
- **Automated unit tests** in [algorithm/test_autocorrect.py](algorithm/test_autocorrect.py) and [data/test_catalog_generator.py](data/test_catalog_generator.py) (9 tests total).

### What the Project Does Not Claim to Implement
- Damerau-Levenshtein (transpositions have cost **2**, not 1).
- Keyboard-proximity weighting, phonetic matching, query-log learning, or personalization.
- Sub-linear indexing structures such as BK-Trees, Tries, length-bucketed arrays, or SymSpell.
- Live marketplace data (prices, ratings, and review counts in `data/catalog.json` are illustrative demo values).
- User authentication, cart, checkout, or a database layer.

---

## 4. Team Contributions

| Roll Number | Name | Role |
|---|---|---|
| `25315A6709` | **Yashwanthi Nagapuri** | Benchmarking & Results |
| `24311A05GV` | **Kadipikonda Anusha** | GitHub Documentation & Frontend Development |
| `24311A05EA` | **N Nikhil** | Data Generation & Core Algorithm |

---

## 5. System Architecture

The frontend and backend run from the same Python HTTP server (`backend/server.py`) with no database or third-party Python dependencies.

```mermaid
flowchart LR
    U["User Query + Threshold T"] --> API["Python REST API (backend/server.py)"]
    API --> TOK["Normalize & Split Tokens"]
    TOK --> FILT["Length Filter: |len(w) - len(q)| <= T"]
    FILT --> DP["Rolling-Row Levenshtein DP (2 rows)"]
    DP --> RANK["Rank: distance ASC, frequency DESC, word ASC"]
    RANK --> UI["Non-Destructive 'Did you mean?' + Exact Product Matches"]

    DATA["data/*.json (140 products, 454 search terms, 10k dict)"] -.-> API
    BENCH["benchmark/*.json & *.png (1k-500k results)"] -.-> API
```

### Repository Structure

```text
.
├── .github/workflows/pages.yml      # GitHub Pages static workflow (see Deployment note)
├── algorithm/
│   ├── __init__.py                  # Package exports
│   ├── autocorrect.py               # Naive & Optimized DP, phrase search, DP matrix trace
│   └── test_autocorrect.py          # 8 core algorithm unit tests
├── backend/
│   └── server.py                    # Zero-dependency ThreadingHTTPServer API + static server
├── benchmark/
│   ├── BenchmarkRunner.java         # Single-threaded Java benchmark (1k–500k)
│   ├── ChartGenerator.java          # Generates summary PNG charts
│   ├── DetailedChartGenerator.java  # Per-query CSV plotter (see note in Section 12)
│   ├── benchmark.py                 # Python runtime benchmark (1k & 10k default)
│   ├── benchmark_chart.png          # Latency & DP-calculations chart
│   ├── memory_precision_chart.png   # Peak DP workspace & Precision@5 chart
│   ├── benchmark_report.csv         # Per-query Java CSV output (5,000 rows, 26 cols)
│   ├── results_java.json            # Java 25.0.1 measured results (1k–500k)
│   ├── results_python.json          # Python 3.11.9 measured results (1k & 10k)
│   ├── datasets/
│   │   ├── dict_500k.tsv            # 500,000-word benchmark dictionary
│   │   └── queries_100.tsv          # 100 fixed benchmark queries (88 typos + 12 __NONE__)
│   └── graphs/                      # Output folder for DetailedChartGenerator (currently empty)
├── data/
│   ├── catalog.json                 # 140 illustrative products across 8 categories
│   ├── catalog_generator.py         # Deterministic data & dataset generator (SEED = 42)
│   ├── dictionary.json              # 10,000-word general dictionary (stats & histogram)
│   ├── search_dictionary.json       # 454-term product vocabulary (live suggestions)
│   └── test_catalog_generator.py    # 1 product-vocabulary filtering test
└── frontend/
    ├── app.js                       # API client, UI logic, and GitHub Pages JS fallback
    ├── index.html                   # 4-tab web interface + Team Contributions section
    └── styles.css                   # Responsive styling
```

---

## 6. Dataset Description

All datasets are deterministically generated by [data/catalog_generator.py](data/catalog_generator.py) (`SEED = 42` for vocabularies, `seed = 123` for benchmark queries).

| Dataset File | Records | Word Length Range | Used By | Purpose |
|---|---:|---:|---|---|
| `data/catalog.json` | **140 products** (8 categories) | — | `backend/server.py` (`/api/products`, `/api/search`) | Product browsing and exact whole-token retrieval |
| `data/search_dictionary.json` | **454 unique terms** | 2–12 | `backend/server.py` (`/api/search`, `/api/compare`) | Live spelling suggestions restricted to catalog vocabulary |
| `data/dictionary.json` | **10,000 unique terms** | 2–21 | `backend/server.py` (`/api/dictionary/stats`, `/api/health`) | General dictionary length distribution & category stats |
| `benchmark/datasets/dict_500k.tsv` | **500,000 unique terms** | 2–24 | `BenchmarkRunner.java`, `benchmark.py` | Shared prefix-sliced dictionary (`1k`, `10k`, `50k`, `100k`, `500k`) |
| `benchmark/datasets/queries_100.tsv` | **100 queries** | 2–16 | `BenchmarkRunner.java`, `benchmark.py` | Fixed evaluation set: **88** typo queries + **12** uncorrectable (`__NONE__`) |

### Catalog Category Breakdown (`data/catalog.json` — 140 Products)

| Category | Products |
|---|---:|
| Mobiles | 20 |
| Accessories | 18 |
| Audio | 18 |
| Books & Smart | 18 |
| Laptops | 18 |
| Appliances | 16 |
| Fashion | 16 |
| Watches | 16 |
| **Total** | **140** |

### How `catalog_generator.py` Builds the Data
1. **Product catalog (`build_catalog`):** Combines 60 curated base listings (`CATALOG`) with 80 additional demo rows (`EXTRA_PRODUCT_ROWS`) to produce 140 products with fields `id`, `name`, `brand`, `category`, `price`, `mrp`, `rating`, `reviews`, and `tags`. Ratings and review counts for the extra 80 items are deterministically synthesized for demo purposes.
2. **General 10,000-word dictionary (`build_vocabulary(10_000, seed=42, catalog=catalog)`):** Merges curated high-frequency e-commerce/English/tech terms (`CORE_HIGH_FREQ`), tokens from all 140 catalog products, short English words, long technical terms, and combinatorial `prefix + root + suffix` words with Zipf-like exponential frequencies.
3. **454-term product vocabulary (`build_product_vocabulary`):** Collects all lowercase alphabetic tokens from each product's `name`, `brand`, `category`, and `tags`, removes **17 stop words** (`SEARCH_STOP_WORDS`), and keeps only matching entries from the 10,000-word vocabulary so live suggestions stay grounded in the product catalog.
4. **Shared benchmark datasets:** Generates `dict_500k.tsv` with `build_vocabulary(500_000, seed=42)` (seeded from the 60 base `CATALOG` entries) and `queries_100.tsv` by applying 1–2 random insertions, deletions, or substitutions to 88 target words (60 from `CORE_HIGH_FREQ` and 28 sampled from the first 1,000 dictionary words) plus 12 hardcoded gibberish queries marked `__NONE__`.

### How `backend/server.py` Uses the Generated Files
On startup, `load_data()` loads all three JSON files into memory:
- `CATALOG` (140 items) serves product filtering in `match_products()`, which runs strictly on the user's original query unless the user clicks a suggestion.
- `SEARCH_DICTIONARY` (454 terms) powers live spelling suggestions in `/api/search` and the side-by-side comparison in `/api/compare`.
- `DICTIONARY` (10,000 terms) powers `/api/dictionary/stats` (category counts, sample words, and the length histogram used in the UI).

---

## 7. Algorithm and Optimization

### Edit Operations
Standard Levenshtein edit distance measures the minimum number of single-character edits required to transform string `a` (length $M$) into string `b` (length $L$):

| Operation | Transformation | Cost |
|---|---|---:|
| **Match** | Characters are equal (`a[i-1] == b[j-1]`) | `0` |
| **Insert** | Insert `b[j-1]` into `a` | `1` |
| **Delete** | Delete `a[i-1]` from `a` | `1` |
| **Replace (Substitute)** | Replace `a[i-1]` with `b[j-1]` | `1` |

*(Adjacent transpositions such as `ie → ei` are not primitive operations in standard Levenshtein, so they cost **2** edits.)*

### DP Recurrence and Initialization
Let `dp[i][j]` be the minimum edit distance between prefixes `a[0..i-1]` and `b[0..j-1]`:

- **Base cases:**
  - `dp[i][0] = i` for $0 \le i \le M$ (deleting $i$ characters to obtain an empty string).
  - `dp[0][j] = j` for $0 \le j \le L$ (inserting $j$ characters into an empty string).
- **Transition** (for $1 \le i \le M$, $1 \le j \le L$):
  - If `a[i-1] == b[j-1]`:
    `dp[i][j] = dp[i-1][j-1]`
  - Otherwise:
    `dp[i][j] = 1 + min(dp[i-1][j] /* delete */, dp[i][j-1] /* insert */, dp[i-1][j-1] /* replace */)`
- **Final answer:** `dp[M][L]`.

### Naive Approach (`search_naive` / `levenshtein_full_matrix`)
- Allocates a full `(M + 1) × (L + 1)` 2D DP table for every candidate word in the dictionary.
- Evaluates DP against **all $V$ dictionary entries**, even when a word is far too short or far too long to ever be within threshold $T$.

### Optimized Approach (`search_optimized` / `levenshtein_rolling_rows`)
Combines two mathematically exact optimizations that produce the same top-$k$ suggestions and rankings as the naive approach:

1. **Length-Based Candidate Filtering:**
   Before invoking DP, discard any dictionary word $w$ whose length fails:

   $$|\text{len}(w) - \text{len}(q)| \le T$$

   **Why this is mathematically valid:**
   - Replace changes string length by `0`.
   - Insert changes string length by `+1`.
   - Delete changes string length by `-1`.

   Therefore, no single edit can change string length by more than `1`. Transforming `q` into `w` always requires at least $|\text{len}(w) - \text{len}(q)|$ insertions or deletions, so:

   $$d(q, w) \ge |\text{len}(w) - \text{len}(q)|$$

   If $|\text{len}(w) - \text{len}(q)| > T$, then $d(q, w) > T$ is guaranteed, meaning skipping $w$ produces **zero false negatives**.

2. **Rolling-Row DP (Two-Row Space Optimization):**
   Each cell `dp[i][j]` depends only on the current row and the immediately preceding row (left, up, and diagonal-up-left). Older rows are never read again, so storing the full matrix is unnecessary:
   - Swap operands whenever `len(a) > len(b)` so that the row dimension (inner array length) is `min(M, L) + 1`.
   - Maintain only two 1D arrays, `prev` and `curr`, each of length `min(M, L) + 1`.
   - After filling `curr` for each character of the longer string, swap references (`prev, curr = curr, prev`).
   - This strictly reduces DP auxiliary space from $O(M \times L)$ to **$O(\min(M, L))$** while computing the exact same distance.

**Implementation Note:** Rolling rows discard prior rows, so they cannot reconstruct the edit sequence. The interactive visualizer uses `dp_matrix_trace()` (full matrix with backtracking) on demand for a single word pair. In addition, the Python/JS `levenshtein_rolling_rows` helper short-circuits exact matches (`if a == b: return 0, 0, 0`), whereas the Java benchmark runner and Python `levenshtein_full_matrix` run the full DP loop (accounting for a 9-cell difference at $V = 1{,}000$ for the exact match `"dot"`).

---

## 8. Time and Space Complexity

Let $V$ = dictionary size, $M$ = query length, $L$ = candidate word length (or average word length), and $T$ = maximum edit distance.

| Metric | Naive (Full Dictionary + 2D Matrix) | Optimized (Length Filter + Rolling Rows) |
|---|---|---|
| Candidate filtering | $O(V)$ (none skipped) | $O(V)$ scan ($O(1)$ length check per word) |
| Distance per candidate | $O(M \times L)$ | $O(M \times L)$ worst case |
| Total search time (worst case) | $O(V \times M \times L)$ | **$O(V \times M \times L)$** worst case |
| Practical DP evaluations | Always $V$ per query | Only words with $\text{len}(w) \in [M - T, M + T]$ |
| DP auxiliary space | $O(M \times L)$ | **$O(\min(M, L))$** (2 rows, swapped) |
| Dictionary storage | $O(V \times L)$ | $O(V \times L)$ |

**Important:** Length filtering does **not** improve worst-case asymptotic time complexity. If every dictionary word has length inside $[M - T, M + T]$, zero words are pruned and both approaches run in $O(V \times M \times L)$ time. The speedup comes from eliminating a large fraction of impossible candidates in practice.

---

## 9. Benchmarking Methodology

Both approaches are evaluated under identical inputs and constraints:

- **Dictionary sizes ($V$):** `1,000`, `10,000`, `50,000`, `100,000`, and `500,000` (each size is the exact prefix of `benchmark/datasets/dict_500k.tsv`).
- **Fixed query set:** Same **100** ordered queries from `benchmark/datasets/queries_100.tsv` (**88** correctable typos + **12** uncorrectable `__NONE__` queries).
- **Threshold & cutoff:** `T = 2`, Top-`5` ranked results.
- **Repetitions:** **5** repetitions per dictionary size for both approaches. In Java, approach execution order alternates per query (`(r + qi) % 2 == 0`) to reduce ordering bias, and `System.nanoTime()` wraps dictionary scanning, DP computation, candidate collection, and top-k sorting while excluding dataset loading, JIT warmup, and reporting.
- **Output equivalence check:** Verified that Naive and Optimized return identical top-5 `(word, edit_distance, frequency)` lists on every run and size.

### Evaluation Metrics

| Metric | Definition |
|---|---|
| **Average query latency (ms/query)** | Mean wall-clock execution time per query across the 5 repetitions of 100 queries (reported with standard deviation in Java JSON). |
| **DP distance evaluations** | Total number of `(query, dictionary_word)` pairs for which Levenshtein DP was executed across the 100 queries. |
| **Candidates eliminated** | Words rejected in $O(1)$ by the length filter before running DP (`count` and `%` of total dictionary calls). |
| **Peak auxiliary DP workspace** | **Java:** explicit estimated peak bytes per query for the DP buffers only (4-byte `int`, 16-byte array header, 8-byte row references; excludes dictionary, result list, and JVM heap). **Python:** peak bytes tracked by `tracemalloc` for one longest query against the first 200 dictionary entries. |
| **Precision@5** | Total relevant results in the top 5 divided by **fixed denominator `all_queries × 5`** (`100 × 5 = 500`). Each correctable query has 1 relevant expected word; each `__NONE__` query has 0 relevant words. Thus, finding all 88 expected words yields `88 / 500 = 17.60%`. |
| **Top-5 Hit Rate** | Reported **separately** from Precision@5: percentage of the **88 correctable queries only** for which the expected word appears in the top 5 (`88 / 88 = 100.00%`). |
| **No-match accuracy** | Percentage of the **12 uncorrectable (`__NONE__`) queries** that correctly returned an empty suggestion list (`12 / 12 = 100.00%`). |

### Why Both Java and Python Are Benchmarked
The live API server is written in zero-dependency **Python** for readability and simplicity. However, executing 250 million naive DP calls at $V = 500{,}000$ (100 queries × 5 repeats × 500,000 words) is substantially slower in pure Python. Therefore:
- **Java (`BenchmarkRunner.java`)** runs all five required sizes (`1k`–`500k`) single-threaded on the exact same dataset files.
- **Python (`benchmark.py`)** runs the matching live API implementation at `1,000` and `10,000` words by default (with an optional `--all` flag for all five sizes).

---

## 10. Benchmark Results

### A. Full Single-Threaded Benchmark — Java (`benchmark/results_java.json`)

**Runtime:** `Java 25.0.1 (single-threaded, JIT warmed)` • `T = 2` • `100 queries × 5 repeats` • `Top-5`  
*(Per-query raw data is also recorded in [benchmark/benchmark_report.csv](benchmark/benchmark_report.csv) — 5,000 rows, 26 columns.)*

| Dict Size (`V`) | Naive Avg ± Std (ms) | Opt Avg ± Std (ms) | Speedup | Latency Reduction | Naive DP Calls (100q) | Opt DP Calls (100q) | Candidates Eliminated | DP Cells Saved |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1,000** | 1.27 ± 0.57 | **0.33 ± 0.37** | **3.82×** | 73.80% | 100,000 | 41,290 | 58,710 (58.71%) | 61.49% |
| **10,000** | 7.91 ± 1.05 | **1.22 ± 0.14** | **6.50×** | 84.61% | 1,000,000 | 365,549 | 634,451 (63.45%) | 64.61% |
| **50,000** | 28.01 ± 1.97 | **4.30 ± 0.24** | **6.52×** | 84.65% | 5,000,000 | 1,689,663 | 3,310,337 (66.21%) | 66.94% |
| **100,000** | 53.79 ± 1.65 | **7.59 ± 0.23** | **7.09×** | 85.90% | 10,000,000 | 2,962,818 | 7,037,182 (70.37%) | 70.39% |
| **500,000** | 352.93 ± 38.30 | **35.45 ± 3.87** | **9.96×** | **89.96%** | 50,000,000 | 8,180,007 | **41,819,993 (83.64%)** | **79.74%** |

#### Memory, Quality & Equivalence — Java

| Dict Size (`V`) | Peak DP Cells (Naive → Opt) | Est. Peak DP Workspace (Naive → Opt) | Workspace Saved | Precision@5 (`88/500`) | Top-5 Hit Rate (`88/88`) | No-Match Accuracy (`12/12`) | Identical Outputs |
|---:|---:|---:|---:|---:|---:|---:|---|
| **1,000** | 340 → 34 | 1,784 → 168 B | 90.58% | 17.60% | 100.00% | 100.00% | `true` |
| **10,000** | 374 → 34 | 1,920 → 168 B | 91.25% | 17.60% | 100.00% | 100.00% | `true` |
| **50,000** | 391 → 34 | 1,988 → 168 B | 91.55% | 17.60% | 100.00% | 100.00% | `true` |
| **100,000** | 391 → 34 | 1,988 → 168 B | 91.55% | 17.60% | 100.00% | 100.00% | `true` |
| **500,000** | 425 → 34 | 2,124 → 168 B | **92.09%** | 17.60% | 100.00% | 100.00% | `true` |

*Note on $V = 1{,}000$ variance:* Because the Java warmup invokes the inner DP methods directly rather than `runNaive`/`runOptimized`, repetition 1 at $V = 1{,}000$ still experiences minor residual JIT compilation overhead, elevating the standard deviation at the smallest size.

---

### B. Python Runtime Benchmark (`benchmark/results_python.json`)

**Runtime:** `Python 3.11.9 (matches live API server)` • `T = 2` • `100 queries × 5 repeats` • `Top-5`

| Dict Size (`V`) | Naive Avg (ms) | Opt Avg (ms) | Speedup | Latency Reduction | Eliminated | DP Cells Saved | Naive `tracemalloc` Peak | Opt `tracemalloc` Peak | Precision@5 (`88/500`) | Top-5 Hit Rate (`88/88`) | Identical |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **1,000** | 14.26 | **4.75** | **3.00×** | 66.70% | 58.71% | 61.49% | 0.00487 MB | **0.00247 MB** | 17.60% | 100.00% | `true` |
| **10,000** | 261.67 | **82.80** | **3.16×** | 68.36% | 63.45% | 64.61% | 0.00375 MB | **0.00237 MB** | 17.60% | 100.00% | `true` |

*Python note:* Both runtimes eliminate the exact same number of candidates (`58,710` at 1k; `634,451` at 10k) and achieve identical `17.60%` Precision@5, `100.00%` Top-5 Hit Rate, and `100.00%` no-match accuracy (`12/12`). Python's `tracemalloc` peak is measured for a single longest query over the first 200 dictionary words, so it is **not directly comparable** to Java's estimated per-query DP workspace bytes.

### Benchmark Graphs (Generated from Java Results)

![Query Latency and DP Calculations](benchmark/benchmark_chart.png)

![Peak DP Auxiliary Workspace and Precision@5](benchmark/memory_precision_chart.png)

---

## 11. Worked Example and Trade-offs

### Worked Example: `query = "recieve"`
Given dictionary: `receive (900)`, `relieve (500)`, `receiver (400)`, `recipe (300)`, `review (200)`.

| Dictionary Word | Frequency | Standard Levenshtein Distance | Edit Breakdown | Included at `T = 2`? | Included at `T = 1`? |
|---|---:|---:|---|---|---|
| `relieve` | 500 | **1** | Replace `c → l` | Yes (#1) | Yes (#1) |
| `receive` | 900 | **2** | Replace `i → e`, replace `e → i` | Yes (#2) | No (dropped) |
| `recipe` | 300 | **2** | Replace `e → p`, delete `v` | Yes (#3) | No (dropped) |
| `receiver` | 400 | **3** | Replace `i → e`, replace `e → i`, insert `r` | No | No |
| `review` | 200 | **3** | Replace `c → v`, replace `v → w`, delete `e` | No | No |

- **At `T = 2`:** returns `relieve (d=1)`, `receive (d=2)`, `recipe (d=2)`. Notice the intended word `receive` is retained.
- **At `T = 1`:** returns `relieve (d=1)` only — the intended correction `receive` is dropped.

### Key Design & Algorithmic Trade-offs
1. **Standard Levenshtein vs. Transposition Typos:** Standard Levenshtein treats swapping two adjacent letters (`ie → ei`) as two substitutions (**cost 2**). As a result, `relieve` (distance 1, frequency 500) ranks ahead of the intended `receive` (distance 2, frequency 900). Addressing this requires **Damerau-Levenshtein** (adjacent transposition cost 1) or keyboard-proximity weighting.
2. **Length-Filter Pruning Depends on Dictionary Composition:** For `query = "smartphome"` (length 10, `T = 2`), length filtering eliminates:
   - **`40.49%`** (`4,049 / 10,000`) on `data/dictionary.json`, where many generated compound terms cluster near length 10.
   - **`76.43%`** (`347 / 454`) on `data/search_dictionary.json`, the catalog-derived vocabulary used by the live API.
   - **`83.64%`** on average across the 100 queries on the full 500k benchmark dictionary (`dict_500k.tsv`), which has a wider spread of word lengths (`2–24`).
3. **Unchanged Worst-Case Time Complexity:** When all words in a dictionary share similar lengths within $[M - T, M + T]$, length filtering prunes zero entries and runtime remains $O(V \times M \times L)$. Scaling further would require length-bucketed indexes, BK-Trees, or SymSpell.
4. **Non-Destructive `"Did you mean?"` Flow:** Silently rewriting user queries can break legitimate rare brands, model names, or SKUs missing from the dictionary. Running exact product retrieval on what the user typed and offering a clickable suggestion preserves user control and trust.

---

## 12. Installation and Execution

### Requirements
- **Python 3.10+** (verified locally with Python **3.11.9**; no `pip install` or third-party packages required).
- **JDK 17+** (optional; verified locally with OpenJDK **25.0.1**) only for re-running the Java benchmark or regenerating PNG charts.

### 1. Run Unit Tests
```powershell
python -m unittest algorithm/test_autocorrect.py -v
python -m unittest data/test_catalog_generator.py -v
```

### 2. (Optional) Regenerate Datasets
*Rewrites `data/catalog.json`, `data/dictionary.json`, `data/search_dictionary.json`, `benchmark/datasets/dict_500k.tsv`, and `benchmark/datasets/queries_100.tsv`.*
```powershell
python data/catalog_generator.py
```

### 3. Start the Backend Server & Open the Frontend
```powershell
python backend/server.py
```
Open **http://localhost:8000** in your browser. The backend serves both the REST API and the frontend UI from the same port (override with `PORT` and `HOST` environment variables if needed).

### 4. Re-Run Benchmarks & Regenerate Charts
```powershell
# Full Java benchmark across 1k, 10k, 50k, 100k, and 500k words (100 queries x 5 repeats)
# Writes benchmark/results_java.json and benchmark/benchmark_report.csv
javac benchmark\BenchmarkRunner.java
java -cp benchmark BenchmarkRunner

# Python benchmark (runs 1k & 10k by default; pass --all for all five sizes)
# Writes benchmark/results_python.json
python benchmark/benchmark.py

# Regenerate summary PNG charts from benchmark/results_java.json
# Note: also writes docs/architecture_diagram.png and docs/one_slide.png (recreates docs/)
javac -encoding UTF-8 benchmark/ChartGenerator.java
java "-Djava.awt.headless=true" -cp benchmark ChartGenerator
```

> **Known Issue — `DetailedChartGenerator.java`:** [benchmark/DetailedChartGenerator.java](benchmark/DetailedChartGenerator.java) currently validates for **23** CSV columns, whereas `BenchmarkRunner.java` outputs **26** columns in `benchmark/benchmark_report.csv`. Until that validator is updated, running `DetailedChartGenerator` throws an exception and `benchmark/graphs/` remains empty.

---

## 13. API Documentation

All API routes are implemented in [backend/server.py](backend/server.py) and return JSON with permissive CORS headers (`Access-Control-Allow-Origin: *`). `OPTIONS` preflight requests return `204 No Content`.

| Endpoint | Method | Query Parameters | Purpose |
|---|---|---|---|
| `/api/health` | `GET` | — | Returns server status, Team 7 members, `dictionary_size` (`10,000`), `search_dictionary_size` (`454`), and `catalog_size` (`140`). |
| `/api/dictionary/stats` | `GET` | — | Returns word-length histogram, category counts, and first 20 entries from the 10,000-word dictionary (`data/dictionary.json`). |
| `/api/products` | `GET` | `q` (default `""`), `category` (default `"all"`) | Browses/filters the 140-product catalog using whole-token matching across name, brand, category, and tags. |
| `/api/search` | `GET` | `q` (`""`), `maxDistance` (`2`, min `0`), `topK` (`5`, `1–20`), `category` (`"all"`) | Runs phrase-aware AutoCorrect against `search_dictionary.json` (454 terms), returns non-destructive `"Did you mean?"` suggestions, and retrieves products **strictly** for the original query (plus a preview count for the suggested phrase). |
| `/api/compare` | `GET` | `q` (`"smartphome"`), `maxDistance` (`2`, min `0`), `topK` (`5`, `1–20`) | Compares `search_naive` vs `search_optimized` on the first token of `q` using `search_dictionary.json` (454 terms); returns speedup, DP cells saved %, memory saved %, and output equivalence flag. |
| `/api/trace` | `GET` | `a` (`"amazom"`, max 20 chars), `b` (`"amazon"`, max 20 chars) | Computes the full DP matrix, optimal edit path, edit operations, and cell-count comparison (`dp_matrix_trace`). |
| `/api/exercise` | `GET` | — | Computes the PDF sample examples (`"amazom"`, `"cat"`) and the `"recieve"` exercise live at `T = 2` and `T = 1`. |
| `/api/benchmark` | `GET` | — | Returns checked-in `benchmark/results_java.json` (`java_full_benchmark`) and `benchmark/results_python.json` (`python_api_benchmark`). |
| `/charts/<filename>` | `GET` | — | Serves chart PNG files located inside `benchmark/` (e.g., `/charts/benchmark_chart.png`, `/charts/memory_precision_chart.png`). |
| `/` and static paths | `GET` | — | Serves frontend static assets from `frontend/` (falls back to `frontend/index.html` for unknown paths). |

---

## 14. Deployment

### Repository Configuration Status (Verified)
- `render.yaml`, `Procfile`, `vercel.json`, and the `docs/` folder are **not present** in the current repository (they have been removed).
- `.github/workflows/pages.yml` **is** present for optional GitHub Pages static hosting, using the in-browser JS fallback in [frontend/app.js](frontend/app.js).

### Recommended Platform: Render (Web Service)
Because `render.yaml` is not in the repository, configure the service directly in the Render dashboard:

1. Connect the GitHub repository (`main` branch) under **New → Web Service**.
2. Set the service configuration:
   - **Runtime:** Python 3
   - **Build Command:** `python data/catalog_generator.py` *(regenerates all data files with zero pip packages; alternatively omit if relying on committed files)*
   - **Start Command:** `python backend/server.py`
   - **Environment Variable:** `PYTHON_VERSION` = `3.13.3` *(Render automatically supplies `PORT`; `server.py` reads `PORT`, defaulting to `8000`, and binds to `0.0.0.0`.)*
3. **Single-URL Hosting:** Both the REST API (`/api/*`) and the frontend UI (`/`) are served from the **same Render URL**.
4. **Post-Deploy Verification:** Open `https://<your-render-url>/api/health` and confirm `"status": "ok"` along with `dictionary_size: 10000`, `search_dictionary_size: 454`, and `catalog_size: 140`.

> **Note on `.github/workflows/pages.yml`:** The checked-in GitHub Pages workflow currently copies `data/catalog.json` and `data/dictionary.json`, but omits `data/search_dictionary.json`. Because `frontend/app.js` fetches all three JSON files in static mode, GitHub Pages requires adding `cp data/search_dictionary.json _site/data/` to that workflow before deploying there.
