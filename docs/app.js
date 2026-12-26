(() => {
  const I18N = {
    en: {
      appTitle: "Brazil iGaming & iLottery Regulatory Radar",
      appSubtitle: "Automated Daily SPA/MF, SIGAP, DOU & State Lotteries Monitor (08:17 BRT)",
      suggestSourcesBtn: "+ Suggest Sources",
      refreshBtn: "Refresh Data",
      kpiUpdates: "Verified Updates",
      kpiHealth: "Sources Healthy",
      kpiNoise: "False Positives Blocked",
      kpiNoiseMeta: "Filtered by 3-layer AI gate",
      kpiLastRun: "Last Automated Run",
      kpiHoursSaved: "Est. Time Saved",
      hoursSavedMeta: (runs, dailyHrs) => `${runs} run(s) · ~${dailyHrs} hrs/day + 60m/PDF`,
      hoursUnit: "hrs",
      minsUnit: "min",
      tabUpdates: "Verified Updates",
      tabSources: "Monitored Sources",
      tabRuns: "Run Audit Log",
      searchPlaceholder: "Search portaria, state, agency, or keyword…",
      optAllJurisdictions: "All Jurisdictions",
      optAllLevels: "All Levels (Daily)",
      optAllSources: "All Sources (Daily 08:00 BRT)",
      optFederalDaily: "Federal (Daily 08:00 BRT)",
      optStateDaily: "State (Daily 08:00 BRT)",
      optAllImpact: "All Impact Levels",
      optHighImpact: "High Impact",
      optMedImpact: "Medium Impact",
      optInfoImpact: "Info",
      optAllStatus: "All Statuses",
      statusOk: "Healthy",
      statusWarning: "Warning / Fallback",
      statusError: "Error",
      statusPending: "Pending",
      fallbackTitle: "Live Coverage Across SPA/MF, SIGAP, DOU & 16+ State Regulators",
      fallbackDesc:
        "Monitors federal fixed-odds betting & technical specs directly across SPA/MF (gov.br), SIGAP (SERPRO), and the Diário Oficial da União (DOU), alongside state lottery & regulatory agencies including Lottopar, AGEPAR, LOTERJ, ARSESP, LEMG, LOTEP, ARSP, LOTEMA, AGRESE, LOTESUL, CearáPar, SCPar, AGERO, and SEFAZ portals. Whenever a geo-restricted or JS-only portal is unreachable, the monitor automatically checks Google News RSS feeds filtered by Gemini AI—ensuring continuous coverage.",
      colStatus: "Status",
      colSource: "Source",
      colJurisdiction: "Jurisdiction",
      colSchedule: "Schedule",
      colTracked: "Tracked",
      colLastChecked: "Last Checked (BRT)",
      colLink: "Link",
      colFinished: "Finished (BRT)",
      colRunSchedule: "Schedule",
      colMode: "Mode",
      colSourcesOk: "Sources OK / Total",
      colCandidates: "Candidates",
      colNoiseBlocked: "Noise Blocked",
      colVerifiedUpdates: "Verified Updates",
      footerText: "Automated Regulatory Monitoring · Powered by GitHub Actions + Gemini AI Filter",
      footerCredit: "Developed by Joao Victor",
      never: "Never",
      notYetRun: "Not yet run",
      runToInit: "Run workflow to initialize",
      noHighImpact: "No high-impact alerts yet",
      highImpactCount: (n) => `${n} high-impact item(s)`,
      sourcesNeedAttention: (n) => `${n} source(s) using fallback / attention`,
      allPortalsReachable: "All active portals reachable",
      scopeLabel: (s, isBase) => `Scope: ${s}${isBase ? " (baseline)" : ""}`,
      emptyTitle: "No verified regulatory updates matching your filters",
      emptyBody:
        "Only AI-verified iGaming, iLottery, and SIGAP regulatory changes appear here—layout tweaks and unrelated government notices are automatically filtered out.",
      impactBadge: (lvl) =>
        ({ high: "HIGH IMPACT", medium: "MEDIUM IMPACT", info: "INFO" }[lvl] || "MEDIUM IMPACT"),
      detectedPrefix: "Detected",
      confidenceLabel: "Confidence",
      openOfficial: "Open Source →",
      openLink: "Open ↗",
      dailyFederal: "Daily · Federal",
      dailyState: "Daily · State",
      aiSearchTag: " (News RSS + AI)",
      docsTag: " (Docs)",
      modeBaseline: "Baseline",
      modeLive: "Live Monitor",
      noRunsYet: "No runs recorded yet.",
      pdfVerified: "PDF Verified",
      deadlineLabel: "Compliance Deadline:",
      takeawaysLabel: "Key Takeaways:",
    },
    pt: {
      appTitle: "Radar Regulatório de iGaming & iLottery — Brasil",
      appSubtitle: "Monitoramento Diário Automatizado de SPA/MF, SIGAP, DOU e Loterias Estaduais (08:17 BRT)",
      suggestSourcesBtn: "+ Sugerir Fontes",
      refreshBtn: "Atualizar Dados",
      kpiUpdates: "Atualizações Verificadas",
      kpiHealth: "Fontes Saudáveis",
      kpiNoise: "Falsos Positivos Bloqueados",
      kpiNoiseMeta: "Filtrados pela IA em 3 camadas",
      kpiLastRun: "Última Execução",
      kpiHoursSaved: "Tempo Economizado Est.",
      hoursSavedMeta: (runs, dailyHrs) => `${runs} execução(ões) · ~${dailyHrs} h/dia + 60m/PDF`,
      hoursUnit: "h",
      minsUnit: "min",
      tabUpdates: "Atualizações Verificadas",
      tabSources: "Fontes Monitoradas",
      tabRuns: "Histórico de Execuções",
      searchPlaceholder: "Buscar portaria, estado, órgão ou palavra-chave…",
      optAllJurisdictions: "Todas as Jurisdições",
      optAllLevels: "Todos os Níveis (Diário)",
      optAllSources: "Todas as Fontes (Diário 08:00 BRT)",
      optFederalDaily: "Federal (Diário 08:00 BRT)",
      optStateDaily: "Estadual (Diário 08:00 BRT)",
      optAllImpact: "Todos os Impactos",
      optHighImpact: "Alto Impacto",
      optMedImpact: "Médio Impacto",
      optInfoImpact: "Informativo",
      optAllStatus: "Todos os Status",
      statusOk: "Saudável",
      statusWarning: "Aviso / Fallback",
      statusError: "Erro",
      statusPending: "Pendente",
      fallbackTitle: "Cobertura em Vivo em SPA/MF, SIGAP, DOU e 16+ Órgãos Estaduais",
      fallbackDesc:
        "Monitora regras federais de apostas de quota fixa e especificações técnicas diretamente na SPA/MF (gov.br), SIGAP (SERPRO) e Diário Oficial da União (DOU), além de loterias e agências estaduais como Lottopar, AGEPAR, LOTERJ, ARSESP, LEMG, LOTEP, ARSP, LOTEMA, AGRESE, LOTESUL, CearáPar, SCPar, AGERO e portais SEFAZ. Sempre que um portal estadual estiver bloqueado ou indisponível, o monitor consulta automaticamente feeds do Google News RSS filtrados por Gemini AI, garantindo cobertura contínua.",
      colStatus: "Status",
      colSource: "Fonte",
      colJurisdiction: "Jurisdição",
      colSchedule: "Frequência",
      colTracked: "Itens",
      colLastChecked: "Última Verificação (BRT)",
      colLink: "Link",
      colFinished: "Concluído (BRT)",
      colRunSchedule: "Escopo",
      colMode: "Modo",
      colSourcesOk: "Fontes OK / Total",
      colCandidates: "Candidatos",
      colNoiseBlocked: "Ruído Bloqueado",
      colVerifiedUpdates: "Atualizações Verificadas",
      footerText: "Monitoramento Regulatório Automatizado · GitHub Actions + Filtro IA Gemini",
      footerCredit: "Desenvolvido por Joao Victor",
      never: "Nunca",
      notYetRun: "Ainda não executado",
      runToInit: "Execute o workflow para iniciar",
      noHighImpact: "Nenhum alerta de alto impacto ainda",
      highImpactCount: (n) => `${n} item(ns) de alto impacto`,
      sourcesNeedAttention: (n) => `${n} fonte(s) com fallback / atenção`,
      allPortalsReachable: "Todos os portais acessíveis",
      scopeLabel: (s, isBase) => `Escopo: ${s}${isBase ? " (linha de base)" : ""}`,
      emptyTitle: "Nenhuma atualização regulatória verificada para estes filtros",
      emptyBody:
        "Apenas alterações regulatórias de iGaming, iLottery e SIGAP verificadas pela IA aparecem aqui — mudanças visuais e avisos sem relação são filtrados automaticamente.",
      impactBadge: (lvl) =>
        ({ high: "ALTO IMPACTO", medium: "MÉDIO IMPACTO", info: "INFORMATIVO" }[lvl] || "MÉDIO IMPACTO"),
      detectedPrefix: "Detectado em",
      confidenceLabel: "Confiança",
      openOfficial: "Abrir Fonte →",
      openLink: "Abrir ↗",
      dailyFederal: "Diário · Federal",
      dailyState: "Diário · Estadual",
      aiSearchTag: " (RSS + IA)",
      docsTag: " (Docs)",
      modeBaseline: "Linha de Base",
      modeLive: "Monitoramento Ativo",
      noRunsYet: "Nenhuma execução registrada ainda.",
      pdfVerified: "PDF Verificado",
      deadlineLabel: "Prazo / Vigência:",
      takeawaysLabel: "Pontos-Chave:",
    },
  };

  const state = {
    lang: "en",
    updates: [],
    sources: [],
    runs: [],
  };

  function t(key) {
    return I18N[state.lang][key] ?? I18N.en[key] ?? key;
  }

  function applyStaticTranslations() {
    document.documentElement.lang = state.lang === "pt" ? "pt-BR" : "en";
    document.title = t("appTitle");

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      const val = t(key);
      if (typeof val === "string") {
        el.textContent = val;
      }
    });

    const searchInput = document.getElementById("search-input");
    if (searchInput) searchInput.placeholder = t("searchPlaceholder");
  }

  function formatBRT(isoString) {
    if (!isoString) return t("never");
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

  function renderAll() {
    applyStaticTranslations();
    populateJurisdictionFilter();
    renderKPIs();
    renderUpdates();
    renderSources();
    renderRuns();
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

    renderAll();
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

    select.innerHTML =
      `<option value="all">${escapeHtml(t("optAllJurisdictions"))}</option>` +
      jurisdictions.map((j) => `<option value="${escapeHtml(j)}">${escapeHtml(j)}</option>`).join("");
    if (jurisdictions.includes(current)) select.value = current;
  }

  function renderKPIs() {
    const highCount = state.updates.filter((u) => u.impact_level === "high").length;
    document.getElementById("kpi-updates").textContent = String(state.updates.length);
    document.getElementById("kpi-high-impact").textContent =
      highCount > 0 ? t("highImpactCount")(highCount) : t("noHighImpact");

    const okCount = state.sources.filter((s) => s.status === "ok").length;
    const attentionCount = state.sources.filter((s) => s.status === "error" || s.status === "warning").length;
    document.getElementById("kpi-health").textContent = `${okCount} / ${state.sources.length}`;
    document.getElementById("kpi-health-detail").textContent =
      attentionCount > 0 ? t("sourcesNeedAttention")(attentionCount) : t("allPortalsReachable");

    const totalNoise = state.runs.reduce((acc, r) => acc + (r.noise_filtered_out || 0), 0);
    document.getElementById("kpi-noise").textContent = String(totalNoise);

    const lastRun = state.runs[0];
    document.getElementById("kpi-last-run").textContent = lastRun ? formatBRT(lastRun.finished_at) : t("notYetRun");
    document.getElementById("kpi-last-schedule").textContent = lastRun
      ? t("scopeLabel")(lastRun.schedule, lastRun.baseline_mode)
      : t("runToInit");

    // Estimate human compliance engineer time saved:
    // 5 min/source checked + 3 min/noisy candidate triaged + 60 min/verified update (PDF read, bilingual summary, deadlines & takeaways)
    const totalMinutesSaved = state.runs.reduce(
      (acc, r) =>
        acc +
        (r.sources_checked || 0) * 5 +
        (r.noise_filtered_out || 0) * 3 +
        (r.verified_updates || 0) * 60,
      0
    );
    const dailyHrs = ((state.sources.length * 5) / 60).toFixed(1);
    const hoursEl = document.getElementById("kpi-hours-saved");
    const hoursMetaEl = document.getElementById("kpi-hours-meta");
    if (hoursEl && hoursMetaEl) {
      if (totalMinutesSaved < 60) {
        hoursEl.textContent = `${totalMinutesSaved} ${t("minsUnit")}`;
      } else {
        hoursEl.textContent = `${(totalMinutesSaved / 60).toFixed(1)} ${t("hoursUnit")}`;
      }
      hoursMetaEl.textContent = t("hoursSavedMeta")(state.runs.length, dailyHrs);
    }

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
          <h3>${escapeHtml(t("emptyTitle"))}</h3>
          <p>${escapeHtml(t("emptyBody"))}</p>
        </div>
      `;
      return;
    }

    container.innerHTML = filtered
      .map((u) => {
        const summary = state.lang === "pt" ? u.summary_pt || u.summary_en : u.summary_en || u.summary_pt;
        const deadline = state.lang === "pt" ? u.deadlines_pt || u.deadlines_en : u.deadlines_en || u.deadlines_pt;
        const takeaways =
          state.lang === "pt"
            ? (u.key_takeaways_pt && u.key_takeaways_pt.length ? u.key_takeaways_pt : u.key_takeaways_en) || []
            : (u.key_takeaways_en && u.key_takeaways_en.length ? u.key_takeaways_en : u.key_takeaways_pt) || [];
        const impactText = t("impactBadge")(u.impact_level || "medium");
        const confPct = Math.round((u.confidence || 0) * 100);

        const calloutHtml =
          deadline || takeaways.length
            ? `
          <div class="card-callout">
            ${
              deadline
                ? `<div class="card-callout-deadline"><strong>${escapeHtml(t("deadlineLabel"))}</strong> ${escapeHtml(deadline)}</div>`
                : ""
            }
            ${
              takeaways.length
                ? `<div class="card-callout-takeaways"><strong>${escapeHtml(t("takeawaysLabel"))}</strong><ul>${takeaways
                    .map((item) => `<li>${escapeHtml(item)}</li>`)
                    .join("")}</ul></div>`
                : ""
            }
          </div>`
            : "";

        return `
        <article class="update-card">
          <div class="card-meta">
            <span class="badge badge-${escapeHtml(u.impact_level || "medium")}">${escapeHtml(impactText)}</span>
            <span class="badge badge-jurisdiction">${escapeHtml(u.jurisdiction)} · ${escapeHtml(u.agency)}</span>
            ${u.doc_number ? `<span class="badge badge-doc">${escapeHtml(u.doc_number)}</span>` : ""}
            <span class="badge badge-jurisdiction">${escapeHtml(u.category)}</span>
            ${u.pdf_parsed ? `<span class="badge badge-pdf">${escapeHtml(t("pdfVerified"))}</span>` : ""}
          </div>
          <h2 class="card-title">
            <a href="${escapeHtml(u.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(u.title)}</a>
          </h2>
          <p class="card-summary">${escapeHtml(summary)}</p>
          ${calloutHtml}
          <div class="card-footer">
            <span>${escapeHtml(t("detectedPrefix"))} ${escapeHtml(formatBRT(u.detected_at))} BRT · ${escapeHtml(t("confidenceLabel"))} ${confPct}% · ${escapeHtml(u.source_name)}</span>
            <a class="link-btn" href="${escapeHtml(u.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(t("openOfficial"))}</a>
          </div>
        </article>
      `;
      })
      .join("");
  }

  function renderSources() {
    const sched = document.getElementById("source-schedule-filter").value;
    const statusFilter = document.getElementById("source-status-filter").value;

    const filtered = state.sources.filter((s) => {
      if (sched !== "all" && s.schedule !== sched) return false;
      if (statusFilter !== "all" && s.status !== statusFilter) return false;
      return true;
    });

    const statusLabels = {
      ok: t("statusOk"),
      warning: t("statusWarning"),
      error: t("statusError"),
      never_run: t("statusPending"),
    };

    const tbody = document.getElementById("sources-tbody");
    tbody.innerHTML = filtered
      .map((s) => {
        const label = statusLabels[s.status] || s.status;
        const scheduleLabel = s.schedule === "daily" ? t("dailyFederal") : t("dailyState");
        const typeTag =
          s.type === "web_search" ? t("aiSearchTag") : s.type === "docs" ? t("docsTag") : "";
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
          <td><a class="link-btn" href="${escapeHtml(s.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(t("openLink"))}</a></td>
        </tr>
      `;
      })
      .join("");
  }

  function renderRuns() {
    const tbody = document.getElementById("runs-tbody");
    if (!state.runs.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--text-muted);padding:24px;">${escapeHtml(t("noRunsYet"))}</td></tr>`;
      return;
    }

    tbody.innerHTML = state.runs
      .map(
        (r) => `
      <tr>
        <td>${escapeHtml(formatBRT(r.finished_at))}</td>
        <td>${escapeHtml(r.schedule)}</td>
        <td>${r.baseline_mode ? escapeHtml(t("modeBaseline")) : escapeHtml(t("modeLive"))}</td>
        <td>${escapeHtml(r.sources_ok)} / ${escapeHtml(r.sources_checked)}</td>
        <td>${escapeHtml(r.candidates_found)}</td>
        <td>${escapeHtml(r.noise_filtered_out)}</td>
        <td><strong>${escapeHtml(r.verified_updates)}</strong></td>
      </tr>
    `
      )
      .join("");
  }

  // Event bindings
  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((tEl) => {
        tEl.classList.remove("active");
        tEl.setAttribute("aria-selected", "false");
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
    renderAll();
  });

  document.getElementById("lang-pt").addEventListener("click", () => {
    state.lang = "pt";
    document.getElementById("lang-pt").classList.add("active");
    document.getElementById("lang-en").classList.remove("active");
    renderAll();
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
