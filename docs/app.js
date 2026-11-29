(() => {
  const state = {
    lang: "en",
    updates: [],
    sources: [],
    runs: [],
  };

  function formatBRT(isoString) {
    if (!isoString) return "Never";
    const d = new Date(isoString);
    if (Number.isNaN(d.getTime())) return isoString;
    return new Intl.DateTimeFormat("pt-BR", {
      timeZone: "America/Sao_Paulo",
      day: "2-digit",
      month: "2-digit",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    }).format(d);
  }

  function escapeHtml(str) {
    return String(str ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  async function fetchJson(path, fallback) {
    try {
      const resp = await fetch(`${path}?v=${Date.now()}`);
      if (!resp.ok) return fallback;
      return await resp.json();
    } catch {
      return fallback;
    }
  }

  async function loadAllData() {
    const [rawState, rawUpdates, rawRuns] = await Promise.all([
      fetchJson("data/state.json", { sources: {} }),
      fetchJson("data/updates.json", []),
      fetchJson("data/runs.json", []),
    ]);

    state.updates = Array.isArray(rawUpdates) ? rawUpdates : [];
    state.runs = Array.isArray(rawRuns) ? rawRuns : [];
    state.sources = Object.values(rawState.sources || {}).sort((a, b) => {
      if (a.schedule !== b.schedule) return a.schedule === "daily" ? -1 : 1;
      return (a.jurisdiction || "").localeCompare(b.jurisdiction || "");
    });

    populateJurisdictionFilter();
    renderKPIs();
    renderUpdates();
    renderSources();
    renderRuns();
  }

  function populateJurisdictionFilter() {
    const select = document.getElementById("filter-jurisdiction");
    const current = select.value;
    const jurisdictions = Array.from(
      new Set([
        ...state.sources.map((s) => s.jurisdiction),
        ...state.updates.map((u) => u.jurisdiction),
      ])
    ).filter(Boolean).sort();

    select.innerHTML = `<option value="all">All Jurisdictions</option>` +
      jurisdictions.map((j) => `<option value="${escapeHtml(j)}">${escapeHtml(j)}</option>`).join("");
    if (jurisdictions.includes(current)) select.value = current;
  }

  function renderKPIs() {
    const highCount = state.updates.filter((u) => u.impact_level === "high").length;
    document.getElementById("kpi-updates").textContent = String(state.updates.length);
    document.getElementById("kpi-high-impact").textContent =
      highCount > 0 ? `${highCount} high-impact item(s)` : "No high-impact alerts yet";

    const okCount = state.sources.filter((s) => s.status === "ok").length;
    const errCount = state.sources.filter((s) => s.status === "error").length;
    document.getElementById("kpi-health").textContent = `${okCount} / ${state.sources.length}`;
    document.getElementById("kpi-health-detail").textContent =
      errCount > 0 ? `${errCount} source(s) need attention` : "All active portals reachable";

    const totalNoise = state.runs.reduce((acc, r) => acc + (r.noise_filtered_out || 0), 0);
    document.getElementById("kpi-noise").textContent = String(totalNoise);

    const lastRun = state.runs[0];
    document.getElementById("kpi-last-run").textContent = lastRun ? formatBRT(lastRun.finished_at) : "Not yet run";
    document.getElementById("kpi-last-schedule").textContent = lastRun
      ? `Scope: ${lastRun.schedule}${lastRun.baseline_mode ? " (baseline)" : ""}`
      : "Run workflow to initialize";

    document.getElementById("badge-updates").textContent = String(state.updates.length);
    document.getElementById("badge-sources").textContent = String(state.sources.length);
    document.getElementById("badge-runs").textContent = String(state.runs.length);
  }

  function renderUpdates() {
    const q = document.getElementById("search-input").value.trim().toLowerCase();
    const jur = document.getElementById("filter-jurisdiction").value;
    const sched = document.getElementById("filter-schedule").value;
    const imp = document.getElementById("filter-impact").value;

    const filtered = state.updates.filter((u) => {
      if (jur !== "all" && u.jurisdiction !== jur) return false;
      if (sched !== "all" && u.schedule !== sched) return false;
      if (imp !== "all" && u.impact_level !== imp) return false;
      if (q) {
        const hay = `${u.title} ${u.jurisdiction} ${u.agency} ${u.doc_number || ""} ${u.summary_en} ${u.summary_pt} ${u.category}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const container = document.getElementById("updates-list");
    if (!filtered.length) {
      container.innerHTML = `
        <div class="empty-state">
          <h3>No verified regulatory updates matching your filters</h3>
          <p>Only AI-verified iGaming, iLottery, and SIGAP regulatory changes appear here—layout tweaks and unrelated government notices are automatically filtered out.</p>
        </div>
      `;
      return;
    }

    container.innerHTML = filtered.map((u) => {
      const summary = state.lang === "pt" ? (u.summary_pt || u.summary_en) : (u.summary_en || u.summary_pt);
      const impactLabel = (u.impact_level || "medium").toUpperCase();
      const confPct = Math.round((u.confidence || 0) * 100);
      return `
        <article class="update-card">
          <div class="card-meta">
            <span class="badge badge-${escapeHtml(u.impact_level || "medium")}">${escapeHtml(impactLabel)} IMPACT</span>
            <span class="badge badge-jurisdiction">${escapeHtml(u.jurisdiction)} · ${escapeHtml(u.agency)}</span>
            ${u.doc_number ? `<span class="badge badge-doc">${escapeHtml(u.doc_number)}</span>` : ""}
            <span class="badge badge-jurisdiction">${escapeHtml(u.category)}</span>
          </div>
          <h2 class="card-title">
            <a href="${escapeHtml(u.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(u.title)}</a>
          </h2>
          <p class="card-summary">${escapeHtml(summary)}</p>
          <div class="card-footer">
            <span>Detected ${escapeHtml(formatBRT(u.detected_at))} BRT · Confidence ${confPct}% · ${escapeHtml(u.source_name)}</span>
            <a class="link-btn" href="${escapeHtml(u.url)}" target="_blank" rel="noopener noreferrer">Open Official Source →</a>
          </div>
        </article>
      `;
    }).join("");
  }

  function renderSources() {
    const sched = document.getElementById("source-schedule-filter").value;
    const statusFilter = document.getElementById("source-status-filter").value;

    const filtered = state.sources.filter((s) => {
      if (sched !== "all" && s.schedule !== sched) return false;
      if (statusFilter !== "all" && s.status !== statusFilter) return false;
      return true;
    });

    const tbody = document.getElementById("sources-tbody");
    tbody.innerHTML = filtered.map((s) => {
      const statusLabels = { ok: "Healthy", warning: "Warning", error: "Error", never_run: "Pending" };
      const label = statusLabels[s.status] || s.status;
      const scheduleLabel = s.schedule === "daily" ? "Daily · Federal" : "Daily · State";
      const typeTag = s.type === "web_search" ? " (AI Search)" : s.type === "docs" ? " (Docs)" : "";
      return `
        <tr>
          <td>
            <span class="status-dot status-${escapeHtml(s.status)}">${escapeHtml(label)}</span>
            ${s.error_message ? `<span class="source-error-note">${escapeHtml(s.error_message)}</span>` : ""}
          </td>
          <td><strong>${escapeHtml(s.name)}</strong><span style="color:var(--text-muted)">${escapeHtml(typeTag)}</span></td>
          <td>${escapeHtml(s.jurisdiction)}</td>
          <td>${escapeHtml(scheduleLabel)}</td>
          <td>${escapeHtml(s.items_tracked ?? 0)}</td>
          <td>${escapeHtml(formatBRT(s.last_checked))}</td>
          <td><a class="link-btn" href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer">Open ↗</a></td>
        </tr>
      `;
    }).join("");
  }

  function renderRuns() {
    const tbody = document.getElementById("runs-tbody");
    if (!state.runs.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:24px;">No runs recorded yet.</td></tr>`;
      return;
    }

    tbody.innerHTML = state.runs.map((r) => `
      <tr>
        <td>${escapeHtml(formatBRT(r.finished_at))}</td>
        <td>${escapeHtml(r.schedule)}</td>
        <td>${r.baseline_mode ? "Baseline" : "Live Monitor"}</td>
        <td>${escapeHtml(r.sources_ok)} / ${escapeHtml(r.sources_checked)}</td>
        <td>${escapeHtml(r.candidates_found)}</td>
        <td>${escapeHtml(r.noise_filtered_out)}</td>
        <td><strong>${escapeHtml(r.verified_updates)}</strong></td>
      </tr>
    `).join("");
  }

  // Event bindings
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => {
        t.classList.remove("active");
        t.setAttribute("aria-selected", "false");
      });
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      btn.setAttribute("aria-selected", "true");
      document.getElementById(`panel-${btn.dataset.tab}`).classList.add("active");
    });
  });

  document.getElementById("lang-en").addEventListener("click", () => {
    state.lang = "en";
    document.getElementById("lang-en").classList.add("active");
    document.getElementById("lang-pt").classList.remove("active");
    renderUpdates();
  });

  document.getElementById("lang-pt").addEventListener("click", () => {
    state.lang = "pt";
    document.getElementById("lang-pt").classList.add("active");
    document.getElementById("lang-en").classList.remove("active");
    renderUpdates();
  });

  ["search-input", "filter-jurisdiction", "filter-schedule", "filter-impact"].forEach((id) => {
    document.getElementById(id).addEventListener("input", renderUpdates);
    document.getElementById(id).addEventListener("change", renderUpdates);
  });

  ["source-schedule-filter", "source-status-filter"].forEach((id) => {
    document.getElementById(id).addEventListener("change", renderSources);
  });

  document.getElementById("refresh-btn").addEventListener("click", loadAllData);

  loadAllData();
})();
