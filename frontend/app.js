// Auto-detect API base: same origin when served by backend/server.py (or deployed),
// or http://localhost:8000 when frontend runs separately (e.g., port 3000 / Live Server).
const API_BASE =
  (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") &&
  window.location.port !== "8000"
    ? "http://localhost:8000"
    : "";

const state = {
  category: "all",
  categories: [],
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

async function apiGet(path) {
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
    if (target === "compare") {
      runCompare();
      runTrace();
    } else if (target === "benchmark" && !state.loadedBenchmark) {
      loadBenchmark();
    } else if (target === "exercise" && !state.loadedExercise) {
      loadExercise();
    }
  });
});

// ---------- Quick query chips ----------
document.querySelectorAll(".chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    const q = chip.dataset.q;
    $("searchInput").value = q;
    $("compareInput").value = q.split(" ")[0];
    state.category = "all";
    document.querySelector('.tab[data-tab="search"]').click();
    runSearch();
  });
});

// ---------- Health Check ----------
async function initHealth() {
  try {
    const data = await apiGet("/api/health");
    $("healthPill").textContent = `● Live • ${fmtNum(data.dictionary_size)} words • ${data.catalog_size} products`;
  } catch (e) {
    $("healthPill").textContent = "Offline (start python backend/server.py)";
    $("healthPill").style.color = "#fca5a5";
  }
}

// ---------- Tab 1: Search ----------
$("searchForm").addEventListener("submit", (e) => {
  e.preventDefault();
  document.querySelector('.tab[data-tab="search"]').click();
  runSearch();
});

$("thresholdSelect").addEventListener("change", () => {
  $("compareThreshold").value = $("thresholdSelect").value;
  runSearch();
});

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
      state.category = btn.dataset.cat;
      runSearch();
    });
  });
}

async function runSearch(overrideQuery) {
  const q = overrideQuery !== undefined ? overrideQuery : $("searchInput").value.trim();
  const maxDistance = $("thresholdSelect").value;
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
      $("searchInput").value = data.did_you_mean;
      runSearch(data.did_you_mean);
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

  // Ranked suggestion chips
  const sugRow = $("suggestionsRow");
  if (corr.suggestions && corr.suggestions.length > 0 && q) {
    sugRow.classList.remove("hidden");
    sugRow.innerHTML =
      `<span class="muted" style="font-weight:700;color:#334155;">Ranked suggestions:</span>` +
      corr.suggestions
        .map(
          (s) => `
          <button class="sug-chip" data-sug="${escapeHtml(s.word)}">
            ${escapeHtml(s.word)}
            <span class="sug-meta">d=${s.edit_distance} • freq=${fmtNum(s.frequency)}</span>
          </button>`
        )
        .join("");
    sugRow.querySelectorAll(".sug-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        $("searchInput").value = btn.dataset.sug;
        runSearch(btn.dataset.sug);
      });
    });
  } else {
    sugRow.classList.add("hidden");
  }

  // Results Meta
  const prods = data.products || [];
  $("resultsMeta").textContent = q
    ? `${prods.length} product(s) matching exact query "${q}"`
    : `Showing all ${prods.length} catalog products`;

  // Product Cards
  const grid = $("productGrid");
  if (prods.length === 0) {
    const preview = data.suggested_products_preview || [];
    if (data.did_you_mean && preview.length > 0) {
      grid.innerHTML = `
        <div class="empty-state">
          <h3>0 exact matches for "${escapeHtml(q)}"</h3>
          <p class="muted">We never silently override your query. Click the suggestion above — or preview top matches for <strong>"${escapeHtml(data.did_you_mean)}"</strong> below:</p>
          <button class="btn-primary" id="jumpSuggestedBtn" style="margin-top:10px;">Search "${escapeHtml(data.did_you_mean)}" (${data.suggested_products_count} items)</button>
        </div>
        ${preview.map(renderProductCard).join("")}
      `;
      $("jumpSuggestedBtn").addEventListener("click", () => {
        $("searchInput").value = data.did_you_mean;
        runSearch(data.did_you_mean);
      });
    } else {
      grid.innerHTML = `
        <div class="empty-state">
          <h3>No matching products found for "${escapeHtml(q)}"</h3>
          <p class="muted">Try another product name or increase the edit-distance threshold T.</p>
        </div>
      `;
    }
  } else {
    grid.innerHTML = prods.map(renderProductCard).join("");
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
$("runCompareBtn").addEventListener("click", runCompare);
$("runTraceBtn").addEventListener("click", runTrace);

async function runCompare() {
  const q = $("compareInput").value.trim() || "smartphome";
  const maxDistance = $("compareThreshold").value;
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
    algoCard("Naive: Full Dictionary 2D Matrix DP", "tag-naive", "O(M × L) aux space", n, "fill-naive") +
    algoCard("Optimized: Length Filter + Rolling Rows", "tag-opt", "O(min(M, L)) aux space", o, "fill-opt");

  // Auto-point DP trace to the best suggestion
  if (o.suggestions && o.suggestions.length > 0 && o.suggestions[0].word !== q) {
    $("traceA").value = data.query;
    $("traceB").value = o.suggestions[0].word;
  }
}

async function runTrace() {
  const a = $("traceA").value.trim() || "amazom";
  const b = $("traceB").value.trim() || "amazon";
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
async function loadBenchmark() {
  state.loadedBenchmark = true;
  // Point chart images to API_BASE so they load on both single-server and split-port setups
  const benchImg = $("benchChartImg");
  const memImg = $("memChartImg");
  if (benchImg) benchImg.src = `${API_BASE}/charts/benchmark_chart.png`;
  if (memImg) memImg.src = `${API_BASE}/charts/memory_precision_chart.png`;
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
        <div class="kpi-sub">${largest.no_match_accuracy_pct}% uncorrectable rejected</div>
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
          <th>Precision@5</th>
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
          <th>Precision@5</th>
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
if ($("benchChartImg")) $("benchChartImg").src = `${API_BASE}/charts/benchmark_chart.png`;
if ($("memChartImg")) $("memChartImg").src = `${API_BASE}/charts/memory_precision_chart.png`;
initHealth();
runSearch();
