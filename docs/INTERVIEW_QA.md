# Interview Q&A & Follow-Up Guide — Team 7 (AutoCorrect)

Every member must be able to answer **all 3 core questions** and the follow-ups **without notes or re-running scripts**.

---

## The 3 Required Interview Questions

### Q1. Why is Levenshtein distance calculated using dynamic programming rather than recursively exploring every possible edit sequence?
- **Direct Answer:** Pure recursion branches 3 ways (insert, delete, substitute) whenever two characters differ, creating massive **overlapping subproblems** — the exact same suffix/prefix pair `(i, j)` gets recomputed exponentially many times, giving **`O(3^(M+L))`** worst-case time.
- **How DP fixes it:** Levenshtein has **optimal substructure**: the minimum cost to transform `a[0..i-1]` into `b[0..j-1]` depends only on the optimal solutions for `(i-1, j)`, `(i, j-1)`, and `(i-1, j-1)`. By tabulating each subproblem once in a grid, time drops from exponential `O(3^(M+L))` to polynomial **`O(M × L)`**.
- **Concrete example:** For two 12-character product names, `3^24 ≈ 282 billion` recursive calls vs **`12 × 12 = 144`** DP cell updates!

### Q2. How do insertion, deletion, and substitution contribute to the DP recurrence?
Let `dp[i][j]` = minimum edits to transform the first `i` chars of `source (a)` into the first `j` chars of `target (b)`.
- **Match (`a[i-1] == b[j-1]`):** No edit needed → **`dp[i-1][j-1]`** (cost `0`, diagonal).
- **Mismatch (`a[i-1] != b[j-1]`):** Take `1 + min` of three transitions:
  1. **Deletion (`dp[i-1][j] + 1`):** Delete `a[i-1]` from `a`, leaving `a[0..i-2]` to match `b[0..j-1]` (move **down** from the cell above).
  2. **Insertion (`dp[i][j-1] + 1`):** Insert `b[j-1]` into `a`, so `a[0..i-1]` only needs to match `b[0..j-2]` (move **right** from the cell to the left).
  3. **Substitution (`dp[i-1][j-1] + 1`):** Replace `a[i-1]` with `b[j-1]`, leaving `a[0..i-2]` to match `b[0..j-2]` (move **diagonally** from top-left).
- **Base cases:** `dp[i][0] = i` (delete all `i` chars to get empty string) and `dp[0][j] = j` (insert all `j` chars).

### Q3. Why can two words with a length difference greater than `T` be safely excluded when the maximum permitted edit distance is `T`?
- **Proof by lower bound:**
  - A **substitution** changes length by `0`.
  - An **insertion** changes length by `+1`.
  - A **deletion** changes length by `-1`.
- Therefore, **no single edit can change the word's length by more than `1`**.
- To bridge a length difference of `|len(a) - len(b)|`, you **must** perform at least `|len(a) - len(b)|` insertions or deletions (plus possibly more substitutions).
- So mathematically: `editDistance(a, b) ≥ |len(a) - len(b)|`.
- Whenever `|len(a) - len(b)| > T`, it is **guaranteed** that `editDistance(a, b) > T`, so skipping it yields **zero false negatives** — mathematically identical output to the naive scan!

---

## Tough Follow-Up Questions Mentors Love to Ask

### F1. "Does rolling-row DP still let you reconstruct the edit operations (`insert`/`delete`/`substitute`)?"
- **No!** Rolling rows overwrite previous rows, so you only get the final integer distance — not the backtrack path.
- **Our design decision:** During search scoring we only need the distance (`search_optimized` uses rolling rows → `O(min(M, L))`). Only when the user opens the **DP Matrix Visualizer** (`/api/trace`) do we run `dp_matrix_trace()` with a full matrix to show the optimal edit sequence. Best of both worlds!

### F2. "Why swap operands so the row width is `min(M, L) + 1`?"
- If a query is 4 chars (`"nike"`) and a dictionary word is 20 chars, allocating rows of length `4 + 1 = 5` instead of `20 + 1 = 21` guarantees auxiliary space is strictly **`O(min(M, L))`** rather than `O(L)`.

### F3. "Wait — doesn't your optimized algorithm STILL have `O(V × M × L)` worst-case time? Why didn't you use a BK-Tree, Trie, or SymSpell?"
- **Be honest and sharp!** Yes, worst-case time is still `O(V × M × L)` if every word in the dictionary has length inside `[M - T, M + T]`, because length filtering still scans all `V` entries in `O(V)`.
- **What we would add next for production scale (10M+ queries/day):**
  1. **Length-bucketed index** (`buckets[len]`) → turns filtering from `O(V)` into `O(1)` bucket lookup!
  2. **SymSpell** (precompute all delete-variants up to `T`) → `O(1)` average hash lookup at the cost of extra memory.
  3. **BK-Tree** (exploits triangle inequality of Levenshtein distance) → prunes entire metric subtrees.
  4. **Trie + DP row sharing** → shares prefix computations across words starting with the same letters.
- For this project, the spec explicitly required comparing **Naive full-dictionary DP** vs **Length-filtered rolling-row DP**.

### F4. "Why did you run the 500k benchmark in Java when your API is in Python?"
- Our live server is zero-dependency Python 3.13 for clean readability and easy deployment.
- At `V = 500,000 × 100 queries × 5 repeats = 250,000,000` naive DP calls, pure Python takes ~55 minutes (too slow to verify cleanly).
- We wrote an identical single-threaded JDK 17 harness (`benchmark/BenchmarkRunner.java`) consuming the **exact same dataset and query files**. Notice cross-runtime consistency: both Java and Python eliminate the exact same `58,710` words at 1k (`58.71%`) and `634,451` words at 10k (`63.45%`), and hit `100%` Precision@5!

### F5. "What happens when someone searches `'recieve'` instead of `'receive'`?" (PDF Exercise)
- Standard Levenshtein distances:
  - `relieve` = **1** (`c → l`)
  - `receive` = **2** (`i → e`, `e → i` — transposition costs 2!)
  - `recipe` = **2** (`e → p`, delete `v`)
  - `receiver` = **3**
  - `review` = **3** (`c → v`, `v → w`, delete `e`)
- At **`T = 2`:** returns `relieve (1)`, `receive (2)`, `recipe (2)` — notice `relieve` beats the much more frequent `receive` (`900` vs `500`)!
- At **`T = 1`:** returns **`relieve (1)` only** — `receive` disappears!
- **Fix in production:** **Damerau-Levenshtein** (adjacent swap costs 1) + **keyboard-proximity weighted substitution** (`m↔n` cheaper than `m↔q`).

### F6. "Bonus: Did you catch any mistakes in the PDF's own sample outputs?"
*(Mention politely ONLY if asked about Sample Examples 1, 2, or the Exercise!)*
- In **Example 1 (`"amazom"`, `T=2`):** `dist("amazom", "amaze") = 2` (substitute `o→e`, delete `m`), so both `amazon (1)` and `amaze (2)` qualify within `T = 2`, not just `amazon`.
- In **Example 2 (`"cat"`, `T=2`):** `dist("cat", "cart") = 1` (single insertion `'r'`), NOT 2! And sorted strictly by frequency DESC gives `car (500), cart (200), bat (100)` — not `bat, car, cart`.
- Our unit tests (`algorithm/test_autocorrect.py`) assert the **mathematically exact** DP outputs!

### F7. "Why did you choose NOT to silently auto-correct?"
- Silently rewriting queries destroys user intent when searching **rare brands, model numbers, or proper nouns** not yet in the dictionary (e.g., a new phone brand `"iQOO"` or a regional brand). Showing a clickable **`"Did you mean?"`** banner gives the user control and matches how real search engines behave when confidence isn't guaranteed.

### F8. "How did you measure auxiliary memory? Isn't peak JVM memory noisy?"
- Great catch! For a single DP call, a rolling buffer is only **`168 bytes`** vs **`1,988 bytes`** for a full matrix (`91.55%` smaller). Coarse heap snapshots (`Runtime.totalMemory() - freeMemory()`) are drowned out by GC jitter. So in Java we report **exact deterministic DP buffer bytes** (both peak single-call AND cumulative allocated MB per query: **`280.08 MB → 9.16 MB` at 500k, `96.73%` saved!**), and in Python we directly measured peak heap allocations with **`tracemalloc`** (`0.00475 MB → 0.00240 MB`).

### F9. "Wait — why does `eliminated%` jump from `58.7%` at 1k to `83.6%` at 500k?"
- The first 1,000 words contain our curated core vocabulary (mostly common 4–10 letter product/English words, close to typical query lengths). As `V` grows to 500k, the dictionary includes far more realistic compound & technical words spanning lengths `12–28` — so a much larger share falls outside `[M - 2, M + 2]` and gets pruned in `O(1)`!

### F10. "What about multi-word e-commerce queries like `'wireles headfones'`?"
- Our API endpoint `/api/search` splits multi-token queries into individual tokens (`"wireles"` → `"wireless"`, `"headfones"` → `"headphones"`), checks each independently without silently rewriting the input, and proposes the combined phrase `"Did you mean: wireless headphones?"` with matching catalog product counts!
