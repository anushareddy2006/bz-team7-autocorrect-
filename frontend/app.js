// Auto-detect runtime mode:
//   - On GitHub Pages (*.github.io): static in-browser JS engine (same algorithms + JSON data)
//   - On localhost separate port (e.g. 3000): calls Python backend at http://localhost:8000
//   - On localhost:8000 or Render: same-origin Python backend API
const IS_STATIC_MODE = window.location.hostname.endsWith(".github.io");
const API_BASE =
  !IS_STATIC_MODE &&
  (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") &&
  window.location.port !== "8000"
    ? "http://localhost:8000"
    : "";

const state = {
  category: "all",
  categories: [],
  comparisonSelection: null,
  loadedBenchmark: false,
  loadedExercise: false,
};

const $ = (id) => document.getElementById(id);
const fmtNum = (n) => Number(n).toLocaleString("en-IN");
const fmtINR = (n) => "₹" + Number(n).toLocaleString("en-IN");

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

// ---------- Static Browser Fallback Engine (used ONLY on GitHub Pages) ----------
let staticCache = null;

async function ensureStaticData() {
  if (staticCache) return staticCache;
  const [catalog, rawDict, rawSearchDict] = await Promise.all([
    fetch("./data/catalog.json").then((r) => r.json()),
    fetch("./data/dictionary.json").then((r) => r.json()),
    fetch("./data/search_dictionary.json").then((r) => r.json()),
  ]);
  const toEntry = (e) => {
    const word = String(e.word).trim().toLowerCase();
    return { word, frequency: Number(e.frequency || 1), length: word.length, category: e.category || "general" };
  };
  const dictionary = rawDict.map(toEntry);
  const searchDictionary = rawSearchDict.map(toEntry);
  const categories = [...new Set(catalog.map((p) => p.category))].sort();
  const lengthHistogram = {};
  const catCounts = {};
  for (const e of dictionary) {
    lengthHistogram[e.length] = (lengthHistogram[e.length] || 0) + 1;
    catCounts[e.category] = (catCounts[e.category] || 0) + 1;
  }
  staticCache = { catalog, dictionary, searchDictionary, categories, lengthHistogram, catCounts };
  return staticCache;
}

function jsLevFullMatrix(a, b) {
  const m = a.length, n = b.length;
  if (m === 0) return [n, 0, n + 1];
  if (n === 0) return [m, 0, m + 1];
  const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = 0; i <= m; i++) dp[i][0] = i;
  for (let j = 1; j <= n; j++) dp[0][j] = j;
  for (let i = 1; i <= m; i++) {
    const ai = a[i - 1];
    const prev = dp[i - 1], curr = dp[i];
    for (let j = 1; j <= n; j++) {
      let best = prev[j] + 1;
      const ins = curr[j - 1] + 1;
      const sub = prev[j - 1] + (ai === b[j - 1] ? 0 : 1);
      if (ins < best) best = ins;
      if (sub < best) best = sub;
      curr[j] = best;
    }
  }
  return [dp[m][n], m * n, (m + 1) * (n + 1)];
}

function jsLevRollingRows(a, b) {
  let m = a.length, n = b.length;
  if (m === 0 || n === 0) return [Math.max(m, n), 0, 0];
  if (a === b) return [0, 0, 0];
  if (m > n) { const t = a; a = b; b = t; const tl = m; m = n; n = tl; }
  let prev = new Array(m + 1);
  let curr = new Array(m + 1);
  for (let i = 0; i <= m; i++) prev[i] = i;
  for (let j = 1; j <= n; j++) {
    const bj = b[j - 1];
    curr[0] = j;
    for (let i = 1; i <= m; i++) {
      let best = prev[i] + 1;
      const del = curr[i - 1] + 1;
      const sub = prev[i - 1] + (a[i - 1] === bj ? 0 : 1);
      if (del < best) best = del;
      if (sub < best) best = sub;
      curr[i] = best;
    }
    const swap = prev; prev = curr; curr = swap;
  }
  return [prev[m], m * n, 2 * (m + 1)];
}

function jsRankSort(a, b) {
  if (a.edit_distance !== b.edit_distance) return a.edit_distance - b.edit_distance;
  if (a.frequency !== b.frequency) return b.frequency - a.frequency;
  return a.word.localeCompare(b.word);
}

function jsSearchNaive(query, dict, maxDist = 2, topK = 5) {
  const q = query.trim().toLowerCase();
  const t0 = performance.now();
  if (!q) {
    return {
      algorithm: "naive_full_matrix", query, normalized_query: q, max_distance: maxDist,
      exact_match: false, did_you_mean: null, suggestions: [], latency_ms: 0,
      total_dictionary_size: dict.length, candidates_evaluated: 0, candidates_eliminated: 0,
      elimination_pct: 0, dp_cells_computed: 0, peak_aux_cells: 0, peak_aux_bytes_est: 0,
    };
  }
  const matches = [];
  let dpCells = 0, peakCells = 0, exactMatch = false;
  for (const e of dict) {
    const [dist, cells, aux] = jsLevFullMatrix(q, e.word);
    dpCells += cells;
    if (aux > peakCells) peakCells = aux;
    if (dist === 0) exactMatch = true;
    if (dist <= maxDist) matches.push({ word: e.word, edit_distance: dist, frequency: e.frequency, category: e.category });
  }
  matches.sort(jsRankSort);
  const suggestions = matches.slice(0, topK);
  const elapsed = +(performance.now() - t0).toFixed(4);
  return {
    algorithm: "naive_full_matrix", query, normalized_query: q, max_distance: maxDist,
    exact_match: exactMatch, did_you_mean: !exactMatch && suggestions.length ? suggestions[0].word : null,
    suggestions, latency_ms: elapsed, total_dictionary_size: dict.length,
    candidates_evaluated: dict.length, candidates_eliminated: 0, elimination_pct: 0,
    dp_cells_computed: dpCells, peak_aux_cells: peakCells, peak_aux_bytes_est: peakCells * 8,
  };
}

function jsSearchOptimized(query, dict, maxDist = 2, topK = 5) {
  const q = query.trim().toLowerCase();
  const t0 = performance.now();
  if (!q) {
    return {
      algorithm: "optimized_filtered_rolling", query, normalized_query: q, max_distance: maxDist,
      exact_match: false, did_you_mean: null, suggestions: [], latency_ms: 0,
      total_dictionary_size: dict.length, candidates_evaluated: 0, candidates_eliminated: 0,
      elimination_pct: 0, dp_cells_computed: 0, peak_aux_cells: 0, peak_aux_bytes_est: 0,
    };
  }
  const minLen = q.length - maxDist, maxLen = q.length + maxDist;
  const cands = dict.filter((e) => e.length >= minLen && e.length <= maxLen);
  const evaluated = cands.length, eliminated = dict.length - evaluated;
  const matches = [];
  let dpCells = 0, peakCells = 0, exactMatch = false;
  for (const e of cands) {
    const [dist, cells, aux] = jsLevRollingRows(q, e.word);
    dpCells += cells;
    if (aux > peakCells) peakCells = aux;
    if (dist === 0) exactMatch = true;
    if (dist <= maxDist) matches.push({ word: e.word, edit_distance: dist, frequency: e.frequency, category: e.category });
  }
  matches.sort(jsRankSort);
  const suggestions = matches.slice(0, topK);
  const elapsed = +(performance.now() - t0).toFixed(4);
  return {
    algorithm: "optimized_filtered_rolling", query, normalized_query: q, max_distance: maxDist,
    exact_match: exactMatch, did_you_mean: !exactMatch && suggestions.length ? suggestions[0].word : null,
    suggestions, latency_ms: elapsed, total_dictionary_size: dict.length,
    candidates_evaluated: evaluated, candidates_eliminated: eliminated,
    elimination_pct: dict.length ? +((eliminated / dict.length) * 100).toFixed(2) : 0,
    dp_cells_computed: dpCells, peak_aux_cells: peakCells, peak_aux_bytes_est: peakCells * 8,
  };
}

function jsMatchProducts(catalog, query, category = "all") {
  const cat = (category || "all").toLowerCase();
  const tokens = (query.toLowerCase().match(/[a-z0-9]+/g) || []);
  const scored = [];
  for (const p of catalog) {
    if (cat && cat !== "all" && p.category.toLowerCase() !== cat) continue;
    if (!tokens.length) { scored.push([1, p.reviews, p]); continue; }
    const hay = new Set((`${p.name} ${p.brand} ${p.category} ${p.tags.join(" ")}`).toLowerCase().match(/[a-z0-9]+/g) || []);
    const hits = tokens.filter((t) => hay.has(t)).length;
    if (hits > 0) {
      let bonus = tokens.includes(p.brand.toLowerCase()) ? 3 : 0;
      if (hits === tokens.length) bonus += 2;
      scored.push([hits * 10 + bonus, p.reviews, p]);
    }
  }
  scored.sort((a, b) => (b[0] - a[0]) || (b[1] - a[1]));
  return scored.map((s) => s[2]);
}

function jsTrace(a, b) {
  const s = a.trim().toLowerCase().slice(0, 20);
  const t = b.trim().toLowerCase().slice(0, 20);
  const m = s.length, n = t.length;
  const dp = Array.from({ length: m + 1 }, () => new Array(n + 1).fill(0));
  for (let i = 0; i <= m; i++) dp[i][0] = i;
  for (let j = 0; j <= n; j++) dp[0][j] = j;
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      dp[i][j] = s[i - 1] === t[j - 1] ? dp[i - 1][j - 1] : 1 + Math.min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1]);
    }
  }
  const path = [], ops = [];
  let i = m, j = n;
  while (i > 0 || j > 0) {
    path.push([i, j]);
    if (i > 0 && j > 0 && s[i - 1] === t[j - 1]) { ops.push({ op: "match", from: s[i - 1], to: t[j - 1], cost: 0 }); i--; j--; }
    else if (i > 0 && j > 0 && dp[i][j] === dp[i - 1][j - 1] + 1) { ops.push({ op: "substitute", from: s[i - 1], to: t[j - 1], cost: 1 }); i--; j--; }
    else if (i > 0 && dp[i][j] === dp[i - 1][j] + 1) { ops.push({ op: "delete", from: s[i - 1], to: "", cost: 1 }); i--; }
    else { ops.push({ op: "insert", from: "", to: t[j - 1], cost: 1 }); j--; }
  }
  path.push([0, 0]); path.reverse(); ops.reverse();
  return {
    source: s, target: t, distance: dp[m][n], matrix: dp, path, operations: ops,
    full_matrix_cells: (m + 1) * (n + 1),
    rolling_row_cells: m > 0 && n > 0 ? 2 * (Math.min(m, n) + 1) : 0,
  };
}

async function staticApiGet(path) {
  const url = new URL(path, "http://local");
  const p = url.pathname;
  const qp = url.searchParams;
  const data = await ensureStaticData();

  if (p === "/api/health") {
    return { status: "ok", mode: "github_pages", dictionary_size: data.dictionary.length, catalog_size: data.catalog.length };
  }
  if (p === "/api/dictionary/stats") {
    return { total_words: data.dictionary.length, length_histogram: data.lengthHistogram, categories: data.catCounts };
  }
  if (p === "/api/search") {
    const q = qp.get("q") || "";
    const maxDist = Number(qp.get("maxDistance") ?? 2);
    const topK = Number(qp.get("topK") ?? 5);
    const category = qp.get("category") || "all";
    const tokens = q.trim().split(/\s+/).filter(Boolean);
    let correction;
    if (tokens.length <= 1) {
      const single = jsSearchOptimized(q, data.searchDictionary, maxDist, topK);
      correction = {
        mode: "single_token", query: q, did_you_mean_phrase: single.did_you_mean, exact_match: single.exact_match,
        token_results: [single], suggestions: single.suggestions, total_latency_ms: single.latency_ms,
        candidates_evaluated: single.candidates_evaluated, candidates_eliminated: single.candidates_eliminated,
        dp_cells_computed: single.dp_cells_computed, peak_aux_cells: single.peak_aux_cells,
      };
    } else {
      const tr = [], outTok = [];
      let anyChg = false, allEx = true, lat = 0, ev = 0, el = 0, cells = 0, aux = 0;
      for (const tok of tokens) {
        const r = jsSearchOptimized(tok, data.searchDictionary, maxDist, topK);
        tr.push(r); lat += r.latency_ms; ev += r.candidates_evaluated; el += r.candidates_eliminated;
        cells += r.dp_cells_computed; aux = Math.max(aux, r.peak_aux_cells);
        if (!r.exact_match) { allEx = false; if (r.did_you_mean) { outTok.push(r.did_you_mean); anyChg = true; } else outTok.push(r.normalized_query); }
        else outTok.push(r.normalized_query);
      }
      correction = {
        mode: "multi_token", query: q, did_you_mean_phrase: !allEx && anyChg ? outTok.join(" ") : null,
        exact_match: allEx, token_results: tr, suggestions: tr[0].suggestions,
        total_latency_ms: +lat.toFixed(4), candidates_evaluated: ev, candidates_eliminated: el,
        dp_cells_computed: cells, peak_aux_cells: aux,
      };
    }
    const products = q.trim() ? jsMatchProducts(data.catalog, q, category) : jsMatchProducts(data.catalog, "", category);
    const dym = correction.did_you_mean_phrase;
    const sugProds = dym ? jsMatchProducts(data.catalog, dym, category) : [];
    return {
      query: q, max_distance: maxDist, did_you_mean: dym, exact_match: correction.exact_match,
      correction, products, product_count: products.length,
      suggested_products_count: sugProds.length, suggested_products_preview: sugProds.slice(0, 6),
      categories: data.categories,
    };
  }
  if (p === "/api/compare") {
    const q = (qp.get("q") || "smartphome").trim().split(/\s+/)[0] || "";
    const maxDist = Number(qp.get("maxDistance") ?? 2);
    const topK = Number(qp.get("topK") ?? 5);
    const n = jsSearchNaive(q, data.searchDictionary, maxDist, topK);
    const o = jsSearchOptimized(q, data.searchDictionary, maxDist, topK);
    const identical = JSON.stringify(n.suggestions) === JSON.stringify(o.suggestions);
    return {
      query: q, max_distance: maxDist, dictionary_size: data.searchDictionary.length, identical_output: identical,
      speedup_x: o.latency_ms > 0 ? +(n.latency_ms / o.latency_ms).toFixed(2) : 0,
      dp_cells_saved_pct: n.dp_cells_computed ? +((1 - o.dp_cells_computed / n.dp_cells_computed) * 100).toFixed(2) : 0,
      memory_saved_pct: n.peak_aux_cells ? +((1 - o.peak_aux_cells / n.peak_aux_cells) * 100).toFixed(2) : 0,
      naive: n, optimized: o,
    };
  }
  if (p === "/api/trace") {
    return jsTrace(qp.get("a") || "amazom", qp.get("b") || "amazon");
  }
  if (p === "/api/exercise") {
    const toDict = (obj) => Object.entries(obj).map(([w, f]) => ({ word: w, frequency: f, length: w.length, category: "example" }));
    const ex1 = toDict({ amazon: 950, amazing: 700, amaze: 300, flipkart: 800 });
    const ex2 = toDict({ bat: 100, car: 500, cart: 200, dog: 900 });
    const recRaw = { receive: 900, relieve: 500, receiver: 400, recipe: 300, review: 200 };
    const rec = toDict(recRaw);
    const dists = {};
    for (const w of Object.keys(recRaw)) dists[w] = jsLevRollingRows("recieve", w)[0];
    return {
      exercise_recieve: {
        query: "recieve", dictionary: recRaw, exact_distances: dists,
        max_distance_2: jsSearchOptimized("recieve", rec, 2, 5),
        max_distance_1: jsSearchOptimized("recieve", rec, 1, 5),
        insight: "Under standard Levenshtein (insertion/deletion/substitution = 1), swapping adjacent letters 'ie' -> 'ei' costs 2, so 'relieve' (distance 1) outranks the intended 'receive' (distance 2). Damerau-Levenshtein fixes this by treating adjacent transposition as cost 1.",
      },
      sample_example_1: {
        query: "amazom", max_distance: 2, result: jsSearchOptimized("amazom", ex1, 2, 5),
        note: "Exact DP gives dist('amazom','amazon')=1 and dist('amazom','amaze')=2 (o->e, delete m), so both qualify within T=2.",
      },
      sample_example_2: {
        query: "cat", max_distance: 2, result: jsSearchOptimized("cat", ex2, 2, 5),
        note: "Exact DP gives dist('cat','car')=1, dist('cat','cart')=1 (insert 'r'), dist('cat','bat')=1; ranked by frequency DESC: car (500), cart (200), bat (100).",
      },
    };
  }
  if (p === "/api/benchmark") {
    const [javaRes, pyRes] = await Promise.all([
      fetch("./benchmark/results_java.json").then((r) => r.json()).catch(() => null),
      fetch("./benchmark/results_python.json").then((r) => r.json()).catch(() => null),
    ]);
    return { java_full_benchmark: javaRes, python_api_benchmark: pyRes };
  }
  throw new Error(`Unknown static route: ${path}`);
}

async function apiGet(path) {
  if (IS_STATIC_MODE) return staticApiGet(path);
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`HTTP ${res.status} on ${path}`);
  return res.json();
}

// ---------- Tabs ----------
document.querySelectorAll(".tab").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    const target = btn.dataset.tab;
    $(`tab-${target}`).classList.add("active");
    if (target === "compare" && !state.comparisonSelection) {
      resetComparison();
    } else if (target === "benchmark" && !state.loadedBenchmark) {
      loadBenchmark();
    } else if (target === "exercise" && !state.loadedExercise) {
      loadExercise();
    }
  });
});

// ---------- Health Check ----------
async function initHealth() {
  try {
    const data = await apiGet("/api/health");
    const tag = data.mode === "github_pages" ? "GitHub Pages • " : "";
    $("healthPill").textContent = `● Live • ${tag}${fmtNum(data.dictionary_size)} words • ${data.catalog_size} products`;
  } catch (e) {
    $("healthPill").textContent = "Offline (start python backend/server.py)";
    $("healthPill").style.color = "#fca5a5";
  }
}

// ---------- Tab 1: Search ----------
$("searchForm").addEventListener("submit", (e) => {
  e.preventDefault();
  resetComparison();
  document.querySelector('.tab[data-tab="search"]').click();
  runSearch(undefined, true);
});

$("thresholdSelect").addEventListener("change", () => {
  if (!readMaxDistance("thresholdSelect")) return;
  resetComparison();
  runSearch(undefined, true);
});

function readMaxDistance(inputId) {
  const input = $(inputId);
  if (!input.value || !input.checkValidity()) {
    input.reportValidity();
    return null;
  }
  return input.value;
}

function resetComparison() {
  state.comparisonSelection = null;
  $("compareInput").value = "";
  $("compareCorrection").value = "";
  $("compareThreshold").value = $("thresholdSelect").value;
  $("compareSummary").innerHTML = `
    <div class="empty-state">Search for a product term to compare it with the top-ranked correction.</div>
  `;
  $("compareCards").innerHTML = "";
  $("traceA").value = "";
  $("traceB").value = "";
  $("traceStats").innerHTML = "";
  $("traceMatrixWrap").innerHTML = "";
  $("traceOps").innerHTML = "";
  $("runTraceBtn").disabled = true;
}

async function setComparisonSelection(query, correction, maxDistance) {
  const typedWord = query.trim().split(/\s+/)[0];
  if (!typedWord || !correction) return;

  state.comparisonSelection = { query: typedWord, correction, maxDistance };
  $("compareInput").value = typedWord;
  $("compareCorrection").value = correction;
  $("compareThreshold").value = maxDistance;
  $("traceA").value = typedWord;
  $("traceB").value = correction;
  $("runTraceBtn").disabled = false;
  await runCompare(typedWord, correction, maxDistance);
}

async function selectCorrection(query, correction, maxDistance) {
  const typedWord = query.trim().split(/\s+/)[0];
  if (!typedWord || !correction) return;

  $("searchInput").value = correction;

  await Promise.all([
    runSearch(correction),
    setComparisonSelection(typedWord, correction, maxDistance),
  ]);
}

function renderCategoryBar(categories) {
  const all = ["all", ...categories];
  $("categoryBar").innerHTML = all
    .map(
      (cat) =>
        `<button class="cat-btn ${state.category === cat ? "active" : ""}" data-cat="${escapeHtml(cat)}">${
          cat === "all" ? "All Categories" : escapeHtml(cat)
        }</button>`
    )
    .join("");
  document.querySelectorAll(".cat-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      resetComparison();
      state.category = btn.dataset.cat;
      $("searchInput").value = "";
      runSearch("");
    });
  });
}

async function runSearch(overrideQuery, compareBestSuggestion = false) {
  const q = overrideQuery !== undefined ? overrideQuery : $("searchInput").value.trim();
  const maxDistance = readMaxDistance("thresholdSelect");
  if (maxDistance === null) return;
  const data = await apiGet(
    `/api/search?q=${encodeURIComponent(q)}&maxDistance=${maxDistance}&topK=5&category=${encodeURIComponent(state.category)}`
  );

  renderCategoryBar(data.categories || []);

  // "Did you mean?" banner (NEVER silently auto-corrects!)
  const dym = $("didYouMeanBox");
  if (!q) {
    dym.classList.add("hidden");
  } else if (data.did_you_mean) {
    dym.className = "dym-box";
    dym.innerHTML = `
      <div class="dym-text">
        Showing results strictly for <strong>"${escapeHtml(q)}"</strong>.
        Did you mean:
        <button class="dym-link" id="applyDymBtn">${escapeHtml(data.did_you_mean)}</button>?
        ${data.suggested_products_count > 0 ? `<span class="muted">(${data.suggested_products_count} matching products available)</span>` : ""}
      </div>
      <span class="dym-badge">No silent auto-correct</span>
    `;
    $("applyDymBtn").addEventListener("click", () => {
      selectCorrection(q, data.did_you_mean, maxDistance);
    });
  } else if (data.exact_match) {
    dym.className = "dym-box dym-exact";
    dym.innerHTML = `
      <div class="dym-text">✓ Exact dictionary match for <strong>"${escapeHtml(q)}"</strong> (edit distance 0).</div>
      <span class="dym-badge" style="background:#d1fae5;color:#065f46;">Verified term</span>
    `;
  } else {
    dym.className = "dym-box dym-none";
    dym.innerHTML = `
      <div class="dym-text">No valid spelling correction found for <strong>"${escapeHtml(q)}"</strong> within edit distance <strong>T = ${maxDistance}</strong>.</div>
      <span class="dym-badge" style="background:#fee2e2;color:#991b1b;">Threshold exceeded</span>
    `;
  }

  // Telemetry strip
  const corr = data.correction;
  const totalElim = corr.candidates_eliminated || 0;
  const totalEval = corr.candidates_evaluated || 0;
  const elimPct = totalElim + totalEval > 0 ? ((totalElim / (totalElim + totalEval)) * 100).toFixed(1) : "0.0";
  $("searchTelemetry").innerHTML = `
    <span class="pill">Latency: <strong>${corr.total_latency_ms} ms</strong></span>
    <span class="pill pill-green">Eliminated by length filter: <strong>${fmtNum(totalElim)} (${elimPct}%)</strong></span>
    <span class="pill">DP evaluated: <strong>${fmtNum(totalEval)}</strong></span>
    <span class="pill">DP cells: <strong>${fmtNum(corr.dp_cells_computed)}</strong></span>
    <span class="pill">Peak aux cells: <strong>${corr.peak_aux_cells}</strong></span>
  `;

  // Ranked suggestions in a vertical dropdown
  const sugDropdown = $("suggestionsDropdown");
  const rankedSuggestions =
    corr.mode === "multi_token" && data.did_you_mean
      ? [{
          word: data.did_you_mean,
          edit_distance: corr.token_results.reduce(
            (sum, result) => {
              const suggestion = result.suggestions[0];
              return sum + (suggestion ? suggestion.edit_distance : 0);
            },
            0
          ),
          frequency: Math.max(
            ...corr.token_results.map((result) =>
              result.suggestions[0] ? result.suggestions[0].frequency : 1
            )
          ),
          category: "phrase",
        }]
      : corr.suggestions;
  if (rankedSuggestions && rankedSuggestions.length > 0 && q) {
    sugDropdown.classList.remove("hidden");
    sugDropdown.open = true;
    $("suggestionsList").innerHTML = rankedSuggestions
      .map(
        (s, index) => `
        <button type="button" class="sug-item" data-sug="${escapeHtml(s.word)}">
          <span class="sug-rank">${index + 1}</span>
          <span class="sug-word">${escapeHtml(s.word)}</span>
          <span class="sug-meta">Distance ${s.edit_distance} · Frequency ${fmtNum(s.frequency)}</span>
        </button>`
      )
      .join("");
    $("suggestionsList").querySelectorAll(".sug-item").forEach((btn) => {
      btn.addEventListener("click", () => {
      selectCorrection(q, btn.dataset.sug, maxDistance);
      });
    });
  } else {
    sugDropdown.classList.add("hidden");
    $("suggestionsDropdown").open = false;
  }

  // Results Meta
  const exactProds = data.products || [];
  const suggestedProds =
    !exactProds.length && data.did_you_mean && data.suggested_products_preview
      ? data.suggested_products_preview
      : [];
  const prods = exactProds.length ? exactProds : suggestedProds;
  const resultsMeta = $("resultsMeta");
  if (prods.length > 0) {
    resultsMeta.classList.remove("hidden");
    if (!exactProds.length && data.did_you_mean) {
      resultsMeta.textContent = `${prods.length} suggested product(s) for correction "${data.did_you_mean}"`;
    } else {
      resultsMeta.textContent = q
        ? `${prods.length} product(s) matching exact query "${q}"`
        : `Showing all ${prods.length} catalog products`;
    }
  } else {
    resultsMeta.classList.add("hidden");
    resultsMeta.textContent = "";
  }

  // Product Cards
  const grid = $("productGrid");
  grid.innerHTML = prods.map(renderProductCard).join("");

  if (compareBestSuggestion && q && corr.suggestions && corr.suggestions.length > 0) {
    await setComparisonSelection(q, corr.suggestions[0].word, maxDistance);
  }
}

function renderProductCard(p) {
  const off = p.mrp > p.price ? Math.round(((p.mrp - p.price) / p.mrp) * 100) : 0;
  return `
    <div class="product-card">
      <div>
        <div class="prod-brand">${escapeHtml(p.brand)}</div>
        <div class="prod-name">${escapeHtml(p.name)}</div>
        <span class="prod-cat">${escapeHtml(p.category)}</span>
      </div>
      <div>
        <div class="prod-price-row">
          <span class="prod-price">${fmtINR(p.price)}</span>
          ${off > 0 ? `<span class="prod-mrp">${fmtINR(p.mrp)}</span><span class="prod-off">${off}% off</span>` : ""}
        </div>
        <div class="prod-rating">
          <span class="star-badge">${p.rating} ★</span>
          ${fmtNum(p.reviews)} ratings
        </div>
      </div>
    </div>
  `;
}

// ---------- Tab 2: Naive vs Optimized Race + DP Trace ----------
$("runTraceBtn").addEventListener("click", runTrace);

async function runCompare(q, correction, maxDistance) {
  if (!q || !correction || maxDistance === null) return;
  const data = await apiGet(`/api/compare?q=${encodeURIComponent(q)}&maxDistance=${maxDistance}&topK=5`);

  const n = data.naive;
  const o = data.optimized;

  $("compareSummary").innerHTML = `
    <div class="kpi kpi-accent">
      <div class="kpi-label">Measured Speedup</div>
      <div class="kpi-val">${data.speedup_x}×</div>
      <div class="kpi-sub">${n.latency_ms} ms → ${o.latency_ms} ms</div>
    </div>
    <div class="kpi kpi-green">
      <div class="kpi-label">Candidates Eliminated</div>
      <div class="kpi-val">${o.elimination_pct}%</div>
      <div class="kpi-sub">${fmtNum(o.candidates_eliminated)} / ${fmtNum(data.dictionary_size)} skipped</div>
    </div>
    <div class="kpi kpi-blue">
      <div class="kpi-label">DP Cells Saved</div>
      <div class="kpi-val">${data.dp_cells_saved_pct}%</div>
      <div class="kpi-sub">${fmtNum(n.dp_cells_computed - o.dp_cells_computed)} cells avoided</div>
    </div>
    <div class="kpi kpi-green">
      <div class="kpi-label">Peak Aux Memory Saved</div>
      <div class="kpi-val">${data.memory_saved_pct}%</div>
      <div class="kpi-sub">${data.identical_output ? "✓ Identical top-5 output" : "Mismatch!"}</div>
    </div>
  `;

  const maxCells = Math.max(1, n.dp_cells_computed);
  const maxEval = Math.max(1, n.candidates_evaluated);
  const maxMem = Math.max(1, n.peak_aux_cells);
  const maxLat = Math.max(0.01, n.latency_ms, o.latency_ms);

  function algoCard(title, badgeClass, badgeText, r, fillClass) {
    return `
      <div class="card">
        <div class="algo-card-head">
          <h3 style="margin:0;">${title}</h3>
          <span class="${badgeClass}">${badgeText}</span>
        </div>
        <div class="bar-row">
          <div class="bar-label"><span>Latency</span><strong>${r.latency_ms} ms</strong></div>
          <div class="bar-track"><div class="bar-fill ${fillClass}" style="width:${(r.latency_ms / maxLat) * 100}%"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-label"><span>Candidates Evaluated</span><strong>${fmtNum(r.candidates_evaluated)}</strong></div>
          <div class="bar-track"><div class="bar-fill ${fillClass}" style="width:${(r.candidates_evaluated / maxEval) * 100}%"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-label"><span>DP Cells Computed</span><strong>${fmtNum(r.dp_cells_computed)}</strong></div>
          <div class="bar-track"><div class="bar-fill ${fillClass}" style="width:${(r.dp_cells_computed / maxCells) * 100}%"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-label"><span>Peak Aux Cells</span><strong>${fmtNum(r.peak_aux_cells)} cells (~${fmtNum(r.peak_aux_bytes_est)} B)</strong></div>
          <div class="bar-track"><div class="bar-fill ${fillClass}" style="width:${(r.peak_aux_cells / maxMem) * 100}%"></div></div>
        </div>
        <div style="margin-top:12px;font-size:0.84rem;">
          <strong>Top suggestions:</strong>
          ${
            r.suggestions.length
              ? r.suggestions.map((s) => `<span class="dist-badge ok">${escapeHtml(s.word)} (d=${s.edit_distance}, f=${fmtNum(s.frequency)})</span>`).join("")
              : `<span class="muted">None within T=${data.max_distance}</span>`
          }
        </div>
      </div>
    `;
  }

  $("compareCards").innerHTML =
    algoCard("Naive: Full Product Vocabulary 2D Matrix DP", "tag-naive", "O(M × L) aux space", n, "fill-naive") +
    algoCard("Optimized: Length Filter + Rolling Rows", "tag-opt", "O(min(M, L)) aux space", o, "fill-opt");

  $("traceA").value = q;
  $("traceB").value = correction;
  await runTrace();
}

async function runTrace() {
  const a = $("traceA").value.trim();
  const b = $("traceB").value.trim();
  if (!a || !b) return;
  const t = await apiGet(`/api/trace?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`);

  const savedPct = t.full_matrix_cells > 0
    ? ((1 - t.rolling_row_cells / t.full_matrix_cells) * 100).toFixed(1)
    : "0.0";

  $("traceStats").innerHTML = `
    <span class="pill">Edit distance: <strong>${t.distance}</strong></span>
    <span class="pill">Full matrix cells: <strong>${t.full_matrix_cells}</strong></span>
    <span class="pill pill-green">Rolling rows (2 rows): <strong>${t.rolling_row_cells} (${savedPct}% smaller)</strong></span>
  `;

  const pathSet = new Set(t.path.map(([i, j]) => `${i},${j}`));
  const m = t.source.length;
  const n = t.target.length;

  let html = `<table class="dp-table"><thead><tr><th></th><th>ε</th>`;
  for (let j = 0; j < n; j++) html += `<th>${escapeHtml(t.target[j])}</th>`;
  html += `</tr></thead><tbody>`;
  for (let i = 0; i <= m; i++) {
    html += `<tr><th>${i === 0 ? "ε" : escapeHtml(t.source[i - 1])}</th>`;
    for (let j = 0; j <= n; j++) {
      const cls = i === m && j === n ? "final-cell" : pathSet.has(`${i},${j}`) ? "on-path" : "";
      html += `<td class="${cls}">${t.matrix[i][j]}</td>`;
    }
    html += `</tr>`;
  }
  html += `</tbody></table>`;
  $("traceMatrixWrap").innerHTML = html;

  $("traceOps").innerHTML = t.operations
    .map((op) => {
      if (op.op === "match") return `<span class="op-pill op-match">match '${escapeHtml(op.from)}' (0)</span>`;
      if (op.op === "substitute") return `<span class="op-pill op-substitute">sub '${escapeHtml(op.from)}'→'${escapeHtml(op.to)}' (+1)</span>`;
      if (op.op === "insert") return `<span class="op-pill op-insert">ins '${escapeHtml(op.to)}' (+1)</span>`;
      return `<span class="op-pill op-delete">del '${escapeHtml(op.from)}' (+1)</span>`;
    })
    .join("");
}

// ---------- Tab 3: Benchmark ----------
const CHART_BASE = IS_STATIC_MODE ? "./charts" : `${API_BASE}/charts`;

async function loadBenchmark() {
  state.loadedBenchmark = true;
  // Point chart images to CHART_BASE so they load on localhost, Render, and GitHub Pages
  const benchImg = $("benchChartImg");
  const memImg = $("memChartImg");
  if (benchImg) benchImg.src = `${CHART_BASE}/benchmark_chart.png`;
  if (memImg) memImg.src = `${CHART_BASE}/memory_precision_chart.png`;
  const data = await apiGet("/api/benchmark");
  const java = data.java_full_benchmark;
  const py = data.python_api_benchmark;

  if (java && java.results && java.results.length) {
    const largest = java.results[java.results.length - 1];
    $("benchHeadline").innerHTML = `
      <div class="kpi kpi-accent">
        <div class="kpi-label">Headline @ 500k Words</div>
        <div class="kpi-val">${largest.speedup_x}× Faster</div>
        <div class="kpi-sub">${largest.naive_avg_latency_ms} ms → ${largest.optimized_avg_latency_ms} ms/query</div>
      </div>
      <div class="kpi kpi-green">
        <div class="kpi-label">Latency Reduction</div>
        <div class="kpi-val">${largest.latency_reduction_pct}%</div>
        <div class="kpi-sub">100 queries × 5 repeats</div>
      </div>
      <div class="kpi kpi-blue">
        <div class="kpi-label">Candidates Eliminated</div>
        <div class="kpi-val">${largest.elimination_pct}%</div>
        <div class="kpi-sub">${fmtNum(largest.candidates_eliminated)} DP runs skipped</div>
      </div>
      <div class="kpi kpi-green">
        <div class="kpi-label">Precision@5 (T=2)</div>
        <div class="kpi-val">${largest.precision_at_5_pct}%</div>
        <div class="kpi-sub">Expected term relevant; fixed denominator = 5</div>
      </div>
    `;

    $("benchJavaTable").innerHTML = `
      <thead>
        <tr>
          <th>Dict Size (V)</th>
          <th>Naive Avg (ms)</th>
          <th>Opt Avg (ms)</th>
          <th>Speedup</th>
          <th>Naive DP Calls</th>
          <th>Opt DP Calls</th>
          <th>Eliminated</th>
          <th>Aux Mem Saved</th>
          <th>Standard Precision@5</th>
        </tr>
      </thead>
      <tbody>
        ${java.results
          .map(
            (r) => `
          <tr>
            <td>${fmtNum(r.dictionary_size)}</td>
            <td>${r.naive_avg_latency_ms} ms</td>
            <td><strong>${r.optimized_avg_latency_ms} ms</strong></td>
            <td style="color:#059669;font-weight:700;">${r.speedup_x}× (${r.latency_reduction_pct}%)</td>
            <td>${fmtNum(r.naive_total_dp_calculations)}</td>
            <td>${fmtNum(r.optimized_total_dp_calculations)}</td>
            <td>${fmtNum(r.candidates_eliminated)} (${r.elimination_pct}%)</td>
            <td>${r.peak_aux_saved_pct}%</td>
            <td>${r.precision_at_5_pct}%</td>
          </tr>`
          )
          .join("")}
      </tbody>
    `;
  } else {
    $("benchJavaTable").innerHTML = `<tbody><tr><td>No Java benchmark results found yet.</td></tr></tbody>`;
  }

  if (py && py.results && py.results.length) {
    $("benchPythonTable").innerHTML = `
      <thead>
        <tr>
          <th>Dict Size (V)</th>
          <th>Naive Avg (ms)</th>
          <th>Opt Avg (ms)</th>
          <th>Speedup</th>
          <th>Eliminated %</th>
          <th>Naive tracemalloc (MB)</th>
          <th>Opt tracemalloc (MB)</th>
          <th>Standard Precision@5</th>
        </tr>
      </thead>
      <tbody>
        ${py.results
          .map(
            (r) => `
          <tr>
            <td>${fmtNum(r.dictionary_size)}</td>
            <td>${r.naive_avg_latency_ms} ms</td>
            <td><strong>${r.optimized_avg_latency_ms} ms</strong></td>
            <td style="color:#059669;font-weight:700;">${r.speedup_x}×</td>
            <td>${r.elimination_pct}%</td>
            <td>${r.naive_tracemalloc_peak_mb}</td>
            <td>${r.optimized_tracemalloc_peak_mb}</td>
            <td>${r.precision_at_5_pct}%</td>
          </tr>`
          )
          .join("")}
      </tbody>
    `;
  } else {
    $("benchPythonCard").classList.add("hidden");
  }
}

// ---------- Tab 4: Exercise & Histogram ----------
async function loadExercise() {
  state.loadedExercise = true;
  const [ex, stats] = await Promise.all([apiGet("/api/exercise"), apiGet("/api/dictionary/stats")]);

  const rec = ex.exercise_recieve;
  const distBadges = Object.entries(rec.exact_distances)
    .map(
      ([w, d]) =>
        `<span class="dist-badge ${d <= 2 ? "ok" : "skip"}">${escapeHtml(w)}: d=${d} (f=${rec.dictionary[w]})</span>`
    )
    .join("");

  $("exerciseGrid").innerHTML = `
    <div class="card">
      <h3>Required Exercise: <code>"recieve"</code></h3>
      <p class="muted">Individual edit distances (standard Levenshtein):</p>
      <div style="margin:8px 0;">${distBadges}</div>
      <p style="font-size:0.86rem;margin:8px 0;">
        <strong>At T = 2:</strong> ${rec.max_distance_2.suggestions.map((s) => `${s.word} (d=${s.edit_distance})`).join(", ")}<br/>
        <strong>At T = 1:</strong> ${rec.max_distance_1.suggestions.map((s) => `${s.word} (d=${s.edit_distance})`).join(", ")}
      </p>
      <p class="note">${escapeHtml(rec.insight)}</p>
    </div>

    <div class="card">
      <h3>Sample Example 1: <code>"amazom"</code> (T=2)</h3>
      <p style="font-size:0.9rem;">
        Returned: ${ex.sample_example_1.result.suggestions.map((s) => `<span class="dist-badge ok">${s.word} (d=${s.edit_distance}, f=${s.frequency})</span>`).join("")}
      </p>
      <p class="note">${escapeHtml(ex.sample_example_1.note)}</p>
    </div>

    <div class="card">
      <h3>Sample Example 2: <code>"cat"</code> (T=2, tie-break)</h3>
      <p style="font-size:0.9rem;">
        Returned: ${ex.sample_example_2.result.suggestions.map((s) => `<span class="dist-badge ok">${s.word} (d=${s.edit_distance}, f=${s.frequency})</span>`).join("")}
      </p>
      <p class="note">${escapeHtml(ex.sample_example_2.note)}</p>
    </div>
  `;

  // Histogram
  const entries = Object.entries(stats.length_histogram).map(([k, v]) => [Number(k), Number(v)]);
  const maxVal = Math.max(...entries.map(([, v]) => v));
  $("histChart").innerHTML = entries
    .map(
      ([len, count]) => `
      <div class="hist-col" title="Length ${len}: ${fmtNum(count)} words">
        <div class="hist-count">${count}</div>
        <div class="hist-bar" style="height:${Math.max(4, (count / maxVal) * 165)}px"></div>
        <div class="hist-len">${len}</div>
      </div>`
    )
    .join("");
}

// ---------- Boot ----------
if ($("benchChartImg")) $("benchChartImg").src = `${CHART_BASE}/benchmark_chart.png`;
if ($("memChartImg")) $("memChartImg").src = `${CHART_BASE}/memory_precision_chart.png`;
initHealth();
runSearch(undefined, true);
