# 10-Minute Expo Presentation Script — Team 7 (BZ Project)

**Project:** ShopSmart AutoCorrect — E-Commerce Product Search (Amazon / Flipkart)  
**Slide Limit:** **1 Slide Maximum** → Display [`docs/one_slide.png`](one_slide.png) during the pitch/benchmarks, and switch to the live app at `http://localhost:8000` (or your Render URL) for the demo!  
**Rule:** ALL 3 team members MUST speak. Do NOT read off the slide! Do NOT walk through login/signup (we intentionally skipped them).

---

## Role Split (Equal Participation)

| Segment | Time | Speaker | What They Show |
|---|---|---|---|
| **Pitch (STAR)** | 0:00–1:00 | **Yashwanthi Nagapuri** (`25315A6709`) | `docs/one_slide.png` (eyes on judges, no reading!) |
| **Live Demo** | 1:00–4:00 | **Kadipikonda Anusha** (`24311A05GV`) | Live ShopSmart app (`Product Search` + `Naive vs Optimized`) |
| **Algorithm Explanation** | 4:00–6:00 | **N Nikhil** (`24311A05EA`) | Interactive `DP Matrix Visualizer` + `"recieve"` edge case |
| **Benchmark Results** | 6:00–8:00 | **All 3 (split 40s each)** | `Benchmark (1k–500k)` tab / `docs/one_slide.png` |
| **Live Q&A** | 8:00–10:00 | **Any member called on!** | NO notes, NO re-running scripts! |

---

## 0:00–1:00 — STAR Pitch (**Yashwanthi Nagapuri**)

> **S (Situation):** "On e-commerce apps like Amazon and Flipkart, shoppers constantly mistype brand and product names — like searching *'amazom'* or *'wireles headfones'*. A normal keyword search returns zero results and loses the sale."
>
> **T (Task):** "The technical challenge is finding the closest valid dictionary corrections in milliseconds — without running expensive edit-distance DP on all 500,000 words."
>
> **A (Action):** "We built **ShopSmart AutoCorrect**, a faithful model of Levenshtein edit-distance DP using **length-based candidate filtering** to skip impossible words in `O(1)` and **rolling-row DP** to cut auxiliary memory from `O(M × L)` to `O(min(M, L))` — ranking ties by word frequency and showing a *'Did you mean?'* prompt without ever silently rewriting the user's query."
>
> **R (Result):** "Across **500,000 words**, our optimized engine runs **9.23× faster** — cutting average query latency by **89.2%**, from **332.8 ms down to 36.0 ms**, while eliminating **83.6%** of DP calculations with **100% identical outputs**."

*(Stop right at 55–60 seconds! Hand off to Anusha.)*

---

## 1:00–4:00 — Live Demo Walkthrough (**Kadipikonda Anusha**)

1. **Product Search (1:00–2:15):**
   - Click chip **`wireles headfones`** (T = 2).
   - Point out: **"0 exact matches"** — prove we **never silently auto-correct**!
   - Point out the yellow **`Did you mean: wireless headphones?`** banner + telemetry strip (`candidates eliminated %`, `latency ms`).
   - Click **`wireless headphones`** → 10 real Sony / boAt / JBL / Sennheiser products appear!
   - Click **`qzxzqxqz (no match)`** → cleanly reports *"No valid spelling correction found within T = 2"* instead of hallucinating a bogus word.
2. **Naive vs Optimized Live Race (2:15–3:45):**
   - Switch to **Naive vs Optimized** tab.
   - Type **`smartphome`**, click **Run Live Race**.
   - Point out: **real live timing** against the 10,000-word Python API dictionary (`✓ Identical top-5 output`, speedup badge, candidates eliminated %, DP cells saved %, aux memory saved %)!
   - Switch briefly to **`T = 1`** vs **`T = 3`** and show how tightening `T` eliminates even more words while raising `T` lets more candidates survive.
3. **Backup rule:** If the live deploy link stalls for >5 seconds, switch **immediately** to your backup screen recording. Do NOT debug live on stage.

---

## 4:00–6:00 — Algorithm Explanation & Tested Edge Case (**N Nikhil**)

1. **Why DP instead of naive recursion?**
   - Recursive edit distance tries 3 branches (insert, delete, substitute) at every mismatch → exponential `O(3^(M+L))` time due to overlapping subproblems. DP stores each prefix pair `(i, j)` once → `O(M × L)` per word.
2. **Show the Interactive DP Matrix (`amazom` → `amazon`):**
   - Point to the diagonal match cells (`+0`), horizontal insert, vertical delete, and diagonal substitute (`+1`).
   - Point to the memory pill: Full matrix = **49 cells** vs Rolling rows = **14 cells** (2 rows of `min(M, L) + 1`).
3. **Complexity plainly stated:**
   - Worst-case time stays **`O(V × M × L)`** for both if every word survives length filtering.
   - Practically, length filtering discards words with `|len(w) - len(q)| > T` in `O(1)` per word — skipping up to **83.6%** of words at 500k.
   - DP auxiliary space strictly improves from **`O(M × L)`** to **`O(min(M, L))`**.
4. **One edge case we actually tested (`DP Exercise & Distribution` tab):**
   - Show **`recieve`**. Under standard Levenshtein, swapping `ie → ei` costs **2**, so **`relieve` (distance 1)** beats the intended **`receive` (distance 2)** even though `receive` has nearly 2× the frequency (`900` vs `500`). At `T = 1`, `receive` disappears completely! That's why real search engines add **Damerau-Levenshtein** (transposition = cost 1).

---

## 6:00–8:00 — Benchmark Results (**All 3 Members**)

- **Yashwanthi (25s):** Explain setup — 5 sizes (`1k, 10k, 50k, 100k, 500k`), identical mixed dictionaries (English + brands/products + tech terms), **100 queries** (88 random ins/del/sub typos + 12 uncorrectable), **repeated 5 times**.
- **Anusha (30s):** Note engineering honesty — live API is zero-dependency Python 3.13 (`3.18×` faster at 10k: `125.1 ms → 39.4 ms`). Because 250M naive calls at 500k take ~55 min in pure Python, we ran the identical algorithms single-threaded in **JDK 17** on the exact same dataset files.
- **Nikhil (45s):** Walk the curve on **`benchmark_chart.png`**:
  - `1k`: `0.87 ms → 0.17 ms` (**5.26×**)
  - `10k`: `5.88 ms → 1.04 ms` (**5.65×**)
  - `50k`: `28.46 ms → 4.73 ms` (**6.02×**)
  - `100k`: `57.61 ms → 8.82 ms` (**6.53×**)
  - **`500k`: `332.78 ms → 36.04 ms` (`9.23× faster`, `89.17%` lower latency, `83.64%` eliminated, `96.73%` less DP buffer allocated per query, `100%` Precision@5, `100%` uncorrectable rejected, `100%` identical outputs!)**

---

## 8:00–10:00 — Numbers Every Member Must Memorize (No Notes!)

- Headline number @ 500k: **`332.78 ms → 36.04 ms` (`9.23× faster`, `89.2%` latency reduction)**
- Candidates eliminated @ 500k: **`83.64%`** (`41.8M` skipped out of `50M` DP calls per 100 queries)
- Peak single-call auxiliary buffer saved @ 500k: **`91.55%`** (`1,988 B → 168 B`)
- Total DP buffer allocated/query @ 500k: **`280.08 MB → 9.16 MB`** (`96.73%` reduction)
- Precision@5 & Uncorrectable rejection: **`100%` (`88/88` and `12/12`)**
- Python API live @ 10k: **`125.11 ms → 39.37 ms` (`3.18× faster`, `63.45%` eliminated)**
- Complexity: Time `O(V × M × L)` worst case; DP aux space `O(M × L)` → `O(min(M, L))`
- Tested edge case: `"recieve"` → `relieve (d=1)` outranks `receive (d=2)` under standard Levenshtein!
