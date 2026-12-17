(() => {
  const COUNTRIES = [
    // Latin America
    "Argentina", "Brazil", "Chile", "Colombia", "Costa Rica", "Dominican Republic",
    "Ecuador", "El Salvador", "Guatemala", "Honduras", "Mexico", "Nicaragua",
    "Panama", "Paraguay", "Peru", "Puerto Rico", "Uruguay", "Venezuela",
    // North America
    "Canada", "United States",
    // Europe
    "Albania", "Austria", "Belgium", "Bosnia and Herzegovina", "Bulgaria", "Croatia",
    "Cyprus", "Czech Republic", "Denmark", "Estonia", "Finland", "France", "Georgia",
    "Germany", "Gibraltar", "Greece", "Hungary", "Iceland", "Ireland", "Isle of Man",
    "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Montenegro", "Netherlands",
    "North Macedonia", "Norway", "Poland", "Portugal", "Romania", "Serbia", "Slovakia",
    "Slovenia", "Spain", "Sweden", "Switzerland", "Ukraine", "United Kingdom",
    // Other common gaming jurisdictions
    "Australia", "Curacao", "Japan", "Macau", "New Zealand", "Philippines",
    "Singapore", "South Africa", "United Arab Emirates",
  ];

  const I18N = {
    en: {
      pageTitle: "Submit Regulatory Sources",
      pageSubtitle: "Suggest jurisdictions and official regulator URLs for automated monitoring",
      backToDashboard: "← Back to Dashboard",
      bulkTitle: "Have many jurisdictions to add?",
      bulkDesc: "Use this form for a single jurisdiction (with one or multiple URLs), or download our ready-to-fill CSV template for Excel / Google Sheets bulk onboarding.",
      downloadTemplate: "Download CSV Template",
      sec1Title: "Jurisdiction & Ownership",
      sec1Hint: "Applies to all sources you add below.",
      lblRegion: "Region *",
      lblCountry: "Country *",
      lblJurisdiction: "State / Province / Sub-Jurisdiction *",
      lblLanguage: "Primary Document Language *",
      lblOwnerName: "Your Name *",
      lblOwnerEmail: "Owner / Alert Email *",
      sec2Title: "Official Sources to Monitor",
      sec2Hint: "Add one or more legislation pages, gazettes, or technical standards links for this jurisdiction.",
      addSourceBtn: "+ Add Another Source",
      submitBtn: "Submit Sources",
      submittingBtn: "Saving to Google Sheet…",
      previewYamlBtn: "Preview YAML / CSV",
      copyYamlBtn: "Copy YAML",
      copiedBtn: "Copied!",
      downloadCsvBtn: "Download as CSV",
      submitAnotherBtn: "Submit Another Jurisdiction",
      viewYamlSummary: "View generated sources.yaml snippet",
      footerText: "Automated Regulatory Monitoring · Powered by GitHub Actions + Gemini AI Filter",
      footerCredit: "Developed by Joao Victor",
      sourceLabel: (n) => `Source #${n}`,
      removeBtn: "Remove",
      lblAgency: "Regulatory Agency / Authority *",
      phAgency: "e.g. Coljuegos, DGOJ, NJ DGE, SPA/MF",
      lblSourceName: "Short Source Name *",
      phSourceName: "e.g. Legislation Directory, Technical Standards",
      lblUrl: "Exact Page URL to Monitor *",
      phUrl: "https://www.regulator.gov/legislation",
      urlHint: "Include https:// or http:// (if you type www.example.gov, https:// will be added automatically).",
      lblType: "Source Type *",
      typePortal: "Official Regulator Portal / Legislation",
      typeDocs: "Technical / API / Lab Standards Docs",
      typeSearch: "No Direct Website — Monitor via News Only",
      lblSchedule: "Monitoring Priority *",
      schedDaily: "Daily (High Priority)",
      schedWeekly: "Weekly (Standard)",
      lblMultiSector: "Multi-sector government portal? (e.g. Ministry of Finance)",
      multiNo: "No — Dedicated gaming/lottery regulator",
      multiYes: "Yes — Needs keyword filtering",
      lblKeywords: "Local Keywords / Doc Types (optional)",
      phKeywords: "e.g. Resolución, Decreto, iGaming, Lottery",
      lblNotes: "Notes: What should we watch or ignore? (optional)",
      phNotes: "e.g. Only watch the Amendments PDF table; ignore press releases.",
      dupWarning: (name) => `Already monitored in this radar as "${name}".`,
      webhookMissingNotice: "Google Sheets sync is not linked yet — submissions will generate a downloadable CSV and YAML snippet. To auto-save directly into your Google Sheet, paste your Apps Script URL into docs/submit-config.js (see docs/GOOGLE_SHEETS_SETUP.md).",
      savedSuccess: (n) => `Saved ${n} source(s) to Google Sheets! Your team can now validate and import them into the monitor.`,
      savedLocalOnly: (n) => `Prepared ${n} source(s). Download the CSV or copy the YAML below to add them to the monitor.`,
      savedError: (err) => `Could not reach Google Sheets (${err}). Your data is safe below — please download the CSV or copy the YAML.`,
      validationError: "Please fill in all required fields (*) and provide valid http(s) URLs for direct sources.",
    },
    pt: {
      pageTitle: "Sugerir Fontes Regulatórias",
      pageSubtitle: "Cadastre jurisdições e links oficiais de órgãos reguladores para monitoramento automático",
      backToDashboard: "← Voltar ao Dashboard",
      bulkTitle: "Precisa cadastrar várias jurisdições?",
      bulkDesc: "Use este formulário para uma jurisdição (com uma ou várias URLs), ou baixe o modelo CSV pronto para preencher no Excel / Google Sheets em lote.",
      downloadTemplate: "Baixar Modelo CSV",
      sec1Title: "Jurisdição e Responsável",
      sec1Hint: "Aplica-se a todas as fontes adicionadas abaixo.",
      lblRegion: "Região *",
      lblCountry: "País *",
      lblJurisdiction: "Estado / Província / Sub-Jurisdição *",
      lblLanguage: "Idioma Principal dos Documentos *",
      lblOwnerName: "Seu Nome *",
      lblOwnerEmail: "E-mail do Responsável / Alertas *",
      sec2Title: "Fontes Oficiais para Monitorar",
      sec2Hint: "Adicione uma ou mais páginas de legislação, diários oficiais ou normas técnicas para esta jurisdição.",
      addSourceBtn: "+ Adicionar Outra Fonte",
      submitBtn: "Enviar Fontes",
      submittingBtn: "Salvando no Google Sheets…",
      previewYamlBtn: "Pré-visualizar YAML / CSV",
      copyYamlBtn: "Copiar YAML",
      copiedBtn: "Copiado!",
      downloadCsvBtn: "Baixar em CSV",
      submitAnotherBtn: "Cadastrar Outra Jurisdição",
      viewYamlSummary: "Ver trecho gerado para sources.yaml",
      footerText: "Monitoramento Regulatório Automatizado · GitHub Actions + Filtro Gemini AI",
      footerCredit: "Desenvolvido por Joao Victor",
      sourceLabel: (n) => `Fonte #${n}`,
      removeBtn: "Remover",
      lblAgency: "Órgão Regulador / Autoridade *",
      phAgency: "ex: SPA/MF, Coljuegos, DGOJ, Lottopar",
      lblSourceName: "Nome Curto da Fonte *",
      phSourceName: "ex: Diretório de Legislação, Normas Técnicas",
      lblUrl: "URL Exata da Página *",
      phUrl: "https://www.regulador.gov.br/legislacao",
      urlHint: "Inclua https:// ou http:// (se digitar www.exemplo.gov.br, o https:// será adicionado automaticamente).",
      lblType: "Tipo de Fonte *",
      typePortal: "Portal Oficial do Regulador / Legislação",
      typeDocs: "Documentação Técnica / API / Normas de Lab",
      typeSearch: "Sem Site Direto — Monitorar Apenas via Notícias",
      lblSchedule: "Prioridade de Monitoramento *",
      schedDaily: "Diário (Alta Prioridade)",
      schedWeekly: "Semanal (Padrão)",
      lblMultiSector: "Portal governamental multissetorial? (ex: Secretaria da Fazenda)",
      multiNo: "Não — Órgão exclusivo de jogos/loterias",
      multiYes: "Sim — Precisa de filtro por palavras-chave",
      lblKeywords: "Palavras-chave / Tipos de Ato (opcional)",
      phKeywords: "ex: Portaria, Resolução, Edital, Apostas, Loteria",
      lblNotes: "Observações: O que observar ou ignorar? (opcional)",
      phNotes: "ex: Monitorar apenas a tabela de Portarias; ignorar notícias institucionais.",
      dupWarning: (name) => `Esta URL já está monitorada no radar como "${name}".`,
      webhookMissingNotice: "A integração com Google Sheets ainda não foi conectada — o envio vai gerar o CSV e o YAML prontos abaixo. Para salvar automaticamente na sua planilha Google, cole a URL do Apps Script em docs/submit-config.js.",
      savedSuccess: (n) => `${n} fonte(s) salva(s) no Google Sheets! Agora é só validar e importar para o monitor.`,
      savedLocalOnly: (n) => `${n} fonte(s) preparada(s). Baixe o CSV ou copie o YAML abaixo para adicionar ao monitor.`,
      savedError: (err) => `Não foi possível enviar ao Google Sheets (${err}). Seus dados estão salvos abaixo — baixe o CSV ou copie o YAML.`,
      validationError: "Preencha todos os campos obrigatórios (*) e informe URLs válidas (http/https) para fontes diretas.",
    },
  };

  let currentLang = localStorage.getItem("radar_lang") === "pt" ? "pt" : "en";
  let existingUrls = new Map(); // normalized url -> source name
  let lastRows = [];
  let lastYaml = "";

  const t = (key, ...args) => {
    const val = I18N[currentLang][key] ?? I18N.en[key] ?? key;
    return typeof val === "function" ? val(...args) : val;
  };

  const ensureProtocol = (raw) => {
    const trimmed = (raw || "").trim();
    if (!trimmed) return "";
    if (/^https?:\/\//i.test(trimmed)) return trimmed;
    if (/^[a-z0-9-]+(\.[a-z0-9-]+)+([/?#].*)?$/i.test(trimmed)) {
      return "https://" + trimmed;
    }
    return trimmed;
  };

  const isValidHttpUrl = (raw) => {
    try {
      const parsed = new URL(raw);
      return (parsed.protocol === "http:" || parsed.protocol === "https:") && parsed.hostname.includes(".");
    } catch {
      return false;
    }
  };

  const normalizeUrl = (u) => {
    try {
      const parsed = new URL((u || "").trim());
      return (parsed.hostname.replace(/^www\./, "") + parsed.pathname.replace(/\/+$/, "")).toLowerCase();
    } catch {
      return (u || "").trim().toLowerCase().replace(/\/+$/, "");
    }
  };

  const slugify = (str) =>
    (str || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "")
      .slice(0, 36) || "source";

  const getWebhookUrl = () =>
    ((window.INTAKE_CONFIG && window.INTAKE_CONFIG.GOOGLE_SHEETS_WEBHOOK_URL) || "").trim();

  function populateCountries() {
    const dl = document.getElementById("country-list");
    dl.innerHTML = COUNTRIES.map((c) => `<option value="${c}"></option>`).join("");
  }

  async function loadExistingSources() {
    try {
      const res = await fetch("data/state.json?t=" + Date.now());
      if (!res.ok) return;
      const data = await res.json();
      const sources = (data && data.sources) || {};
      Object.values(sources).forEach((s) => {
        if (s && s.url) {
          existingUrls.set(normalizeUrl(s.url), s.name || s.source_id);
        }
      });
    } catch {
      // Optional enhancement; ignore if offline
    }
  }

  function renderWebhookNotice() {
    const notice = document.getElementById("webhook-notice");
    if (!getWebhookUrl()) {
      notice.textContent = t("webhookMissingNotice");
      notice.hidden = false;
    } else {
      notice.hidden = true;
    }
  }

  function applyLang(lang) {
    currentLang = lang;
    localStorage.setItem("radar_lang", lang);
    document.getElementById("lang-en").classList.toggle("active", lang === "en");
    document.getElementById("lang-pt").classList.toggle("active", lang === "pt");

    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (I18N[lang][key] && typeof I18N[lang][key] === "string") {
        el.textContent = I18N[lang][key];
      }
    });

    renderWebhookNotice();
    refreshSourceCardLabels();
  }

  function createSourceCard(index) {
    const card = document.createElement("div");
    card.className = "source-entry";
    card.innerHTML = `
      <div class="source-entry-head">
        <strong class="source-entry-title"></strong>
        <button type="button" class="btn-remove-source"></button>
      </div>
      <div class="form-grid">
        <div class="field">
          <label class="lbl-agency"></label>
          <input name="agency" required />
        </div>
        <div class="field">
          <label class="lbl-source-name"></label>
          <input name="source_name" required />
        </div>
        <div class="field field-full">
          <label class="lbl-url"></label>
          <input name="url" type="text" inputmode="url" required />
          <span class="field-hint url-hint"></span>
          <div class="dup-warning" hidden></div>
        </div>
        <div class="field">
          <label class="lbl-type"></label>
          <select name="type">
            <option value="portal"></option>
            <option value="docs"></option>
            <option value="web_search"></option>
          </select>
        </div>
        <div class="field">
          <label class="lbl-schedule"></label>
          <select name="schedule">
            <option value="daily"></option>
            <option value="weekly" selected></option>
          </select>
        </div>
        <div class="field">
          <label class="lbl-multi"></label>
          <select name="multi_sector">
            <option value="no"></option>
            <option value="yes"></option>
          </select>
        </div>
        <div class="field">
          <label class="lbl-keywords"></label>
          <input name="keywords" />
        </div>
        <div class="field field-full">
          <label class="lbl-notes"></label>
          <textarea name="notes" rows="2"></textarea>
        </div>
      </div>
    `;

    // Live duplicate check & auto-prepend https:// on blur
    const urlInput = card.querySelector('input[name="url"]');
    const dupEl = card.querySelector(".dup-warning");
    const checkDup = () => {
      const cleaned = ensureProtocol(urlInput.value);
      const norm = normalizeUrl(cleaned);
      if (norm && existingUrls.has(norm)) {
        dupEl.textContent = "⚠ " + t("dupWarning", existingUrls.get(norm));
        dupEl.hidden = false;
      } else {
        dupEl.hidden = true;
      }
    };
    urlInput.addEventListener("input", checkDup);
    urlInput.addEventListener("blur", () => {
      const fixed = ensureProtocol(urlInput.value);
      if (fixed && fixed !== urlInput.value) {
        urlInput.value = fixed;
        checkDup();
      }
    });

    // Toggle URL required when web_search is selected
    const typeSelect = card.querySelector('select[name="type"]');
    typeSelect.addEventListener("change", () => {
      urlInput.required = typeSelect.value !== "web_search";
    });

    card.querySelector(".btn-remove-source").addEventListener("click", () => {
      const container = document.getElementById("sources-container");
      if (container.children.length > 1) {
        card.remove();
        refreshSourceCardLabels();
      }
    });

    return card;
  }

  function refreshSourceCardLabels() {
    const cards = Array.from(document.querySelectorAll(".source-entry"));
    cards.forEach((card, idx) => {
      card.querySelector(".source-entry-title").textContent = t("sourceLabel", idx + 1);
      const rmBtn = card.querySelector(".btn-remove-source");
      rmBtn.textContent = t("removeBtn");
      rmBtn.hidden = cards.length === 1;

      card.querySelector(".lbl-agency").textContent = t("lblAgency");
      card.querySelector('input[name="agency"]').placeholder = t("phAgency");
      card.querySelector(".lbl-source-name").textContent = t("lblSourceName");
      card.querySelector('input[name="source_name"]').placeholder = t("phSourceName");
      card.querySelector(".lbl-url").textContent = t("lblUrl");
      card.querySelector('input[name="url"]').placeholder = t("phUrl");
      card.querySelector(".url-hint").textContent = t("urlHint");
      card.querySelector(".lbl-type").textContent = t("lblType");
      const typeOpts = card.querySelectorAll('select[name="type"] option');
      typeOpts[0].textContent = t("typePortal");
      typeOpts[1].textContent = t("typeDocs");
      typeOpts[2].textContent = t("typeSearch");

      card.querySelector(".lbl-schedule").textContent = t("lblSchedule");
      const schedOpts = card.querySelectorAll('select[name="schedule"] option');
      schedOpts[0].textContent = t("schedDaily");
      schedOpts[1].textContent = t("schedWeekly");

      card.querySelector(".lbl-multi").textContent = t("lblMultiSector");
      const multiOpts = card.querySelectorAll('select[name="multi_sector"] option');
      multiOpts[0].textContent = t("multiNo");
      multiOpts[1].textContent = t("multiYes");

      card.querySelector(".lbl-keywords").textContent = t("lblKeywords");
      card.querySelector('input[name="keywords"]').placeholder = t("phKeywords");
      card.querySelector(".lbl-notes").textContent = t("lblNotes");
      card.querySelector('textarea[name="notes"]').placeholder = t("phNotes");
    });
  }

  function collectSubmissionRows() {
    const region = document.getElementById("region").value.trim();
    const country = document.getElementById("country").value.trim();
    const jurisdiction = document.getElementById("jurisdiction").value.trim();
    const language = document.getElementById("language").value.trim();
    const owner_name = document.getElementById("owner_name").value.trim();
    const owner_email = document.getElementById("owner_email").value.trim();

    if (!region || !country || !jurisdiction || !owner_name || !owner_email) {
      return null;
    }

    const cards = Array.from(document.querySelectorAll(".source-entry"));
    const rows = [];
    const submitted_at = new Date().toISOString();

    for (const card of cards) {
      const agency = card.querySelector('input[name="agency"]').value.trim();
      const source_name = card.querySelector('input[name="source_name"]').value.trim();
      const urlInput = card.querySelector('input[name="url"]');
      const url = ensureProtocol(urlInput.value);
      if (url && url !== urlInput.value) urlInput.value = url;
      const type = card.querySelector('select[name="type"]').value;
      const schedule = card.querySelector('select[name="schedule"]').value;
      const multi_sector = card.querySelector('select[name="multi_sector"]').value;
      const keywords = card.querySelector('input[name="keywords"]').value.trim();
      const notes = card.querySelector('textarea[name="notes"]').value.trim();

      if (!agency || !source_name) return null;
      if (type !== "web_search" && !isValidHttpUrl(url)) return null;

      rows.push({
        submitted_at,
        status: "pending",
        region,
        country,
        jurisdiction,
        language,
        agency,
        source_name,
        url: url || "",
        type,
        schedule,
        multi_sector,
        keywords,
        notes,
        owner_name,
        owner_email,
      });
    }
    return rows;
  }

  function yamlEscape(s) {
    return JSON.stringify(String(s || ""));
  }

  function buildYamlSnippet(rows) {
    return rows
      .map((r) => {
        const id = slugify(`${r.country.slice(0, 2)}_${r.jurisdiction}_${r.agency}_${r.source_name}`);
        const fullName = `${r.agency} — ${r.source_name}`;
        const jurLabel =
          r.jurisdiction.toLowerCase() === "federal / national"
            ? r.country
            : `${r.country} — ${r.jurisdiction}`;
        const lines = [
          `  - id: ${id}`,
          `    name: ${yamlEscape(fullName)}`,
          `    jurisdiction: ${yamlEscape(jurLabel)}`,
          `    agency: ${yamlEscape(r.agency)}`,
          `    schedule: ${yamlEscape(r.schedule)}`,
          `    type: ${yamlEscape(r.type)}`,
          `    url: ${yamlEscape(r.url || "https://news.google.com/")}`,
        ];
        if (r.type === "web_search") {
          const q = `"${r.agency}" OR "${jurLabel}" (${r.keywords || "gaming OR betting OR lottery OR regulation"})`;
          lines.push(`    search_query: ${yamlEscape(q)}`);
        } else {
          lines.push(`    content_selectors:`);
          lines.push(`      - "main"`);
          lines.push(`      - "article"`);
          lines.push(`      - "#content"`);
        }
        const metaNote = [
          r.notes,
          `Region: ${r.region}`,
          `Lang: ${r.language}`,
          r.multi_sector === "yes" ? "Multi-sector portal" : "",
          r.keywords ? `Keywords: ${r.keywords}` : "",
          `Owner: ${r.owner_name} <${r.owner_email}>`,
        ]
          .filter(Boolean)
          .join(" | ");
        lines.push(`    notes: ${yamlEscape(metaNote)}`);
        return lines.join("\n");
      })
      .join("\n\n");
  }

  const CSV_COLUMNS = [
    "submitted_at", "status", "region", "country", "jurisdiction", "language",
    "agency", "source_name", "url", "type", "schedule", "multi_sector",
    "keywords", "notes", "owner_name", "owner_email",
  ];

  function rowsToCsv(rows) {
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const header = CSV_COLUMNS.join(",");
    const body = rows.map((r) => CSV_COLUMNS.map((c) => esc(r[c])).join(","));
    return [header, ...body].join("\n") + "\n";
  }

  function downloadFile(filename, content, mime = "text/csv;charset=utf-8;") {
    const blob = new Blob([content], { type: mime });
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  function showResult(kind, message, rows) {
    lastRows = rows;
    lastYaml = buildYamlSnippet(rows);
    const panel = document.getElementById("result-panel");
    const banner = document.getElementById("result-banner");
    banner.className = `result-banner result-${kind}`;
    banner.textContent = message;
    document.getElementById("yaml-output").textContent = lastYaml;
    panel.hidden = false;
    panel.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  async function handleSubmit(e) {
    e.preventDefault();
    const rows = collectSubmissionRows();
    if (!rows) {
      alert(t("validationError"));
      return;
    }

    const webhook = getWebhookUrl();
    if (!webhook) {
      showResult("info", t("savedLocalOnly", rows.length), rows);
      return;
    }

    const btn = document.getElementById("submit-btn");
    btn.disabled = true;
    btn.textContent = t("submittingBtn");

    try {
      // text/plain avoids CORS preflight on Google Apps Script web apps
      const res = await fetch(webhook, {
        method: "POST",
        headers: { "Content-Type": "text/plain;charset=utf-8" },
        body: JSON.stringify({ sources: rows }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      showResult("ok", t("savedSuccess", rows.length), rows);
    } catch (err) {
      showResult("warn", t("savedError", err.message || err), rows);
    } finally {
      btn.disabled = false;
      btn.textContent = t("submitBtn");
    }
  }

  function init() {
    populateCountries();
    loadExistingSources();

    const container = document.getElementById("sources-container");
    container.appendChild(createSourceCard(0));

    document.getElementById("add-source-btn").addEventListener("click", () => {
      container.appendChild(createSourceCard(container.children.length));
      refreshSourceCardLabels();
    });

    document.getElementById("lang-en").addEventListener("click", () => applyLang("en"));
    document.getElementById("lang-pt").addEventListener("click", () => applyLang("pt"));

    document.getElementById("intake-form").addEventListener("submit", handleSubmit);

    document.getElementById("preview-yaml-btn").addEventListener("click", () => {
      const rows = collectSubmissionRows();
      if (!rows) {
        alert(t("validationError"));
        return;
      }
      showResult("info", t("savedLocalOnly", rows.length), rows);
    });

    document.getElementById("copy-yaml-btn").addEventListener("click", async () => {
      if (!lastYaml) return;
      await navigator.clipboard.writeText(lastYaml);
      const btn = document.getElementById("copy-yaml-btn");
      btn.textContent = t("copiedBtn");
      setTimeout(() => (btn.textContent = t("copyYamlBtn")), 1600);
    });

    document.getElementById("download-csv-btn").addEventListener("click", () => {
      if (!lastRows.length) return;
      const slug = slugify(lastRows[0].country || "sources");
      downloadFile(`regulatory_sources_${slug}.csv`, rowsToCsv(lastRows));
    });

    document.getElementById("download-template-btn").addEventListener("click", () => {
      const sampleRows = [
        {
          submitted_at: "",
          status: "pending",
          region: "Latin America",
          country: "Colombia",
          jurisdiction: "Federal / National",
          language: "Spanish",
          agency: "Coljuegos",
          source_name: "Normativa Juegos de Suerte y Azar",
          url: "https://www.coljuegos.gov.co/publicaciones/306332/normativa/",
          type: "portal",
          schedule: "daily",
          multi_sector: "no",
          keywords: "Resolución, Decreto, Juegos Novedosos, Apuestas",
          notes: "Watch new resolutions and technical standards.",
          owner_name: "Regional Lead",
          owner_email: "team@company.com",
        },
        {
          submitted_at: "",
          status: "pending",
          region: "United States",
          country: "United States",
          jurisdiction: "New Jersey",
          language: "English",
          agency: "NJ Division of Gaming Enforcement",
          source_name: "Regulatory Announcements & Bulletins",
          url: "https://www.njoag.gov/about/divisions-and-offices/division-of-gaming-enforcement-home/",
          type: "portal",
          schedule: "daily",
          multi_sector: "no",
          keywords: "iGaming, Sports Wagering, Technical Standards, Bulletin",
          notes: "Ignore press releases; focus on regulatory bulletins.",
          owner_name: "US Compliance",
          owner_email: "us-compliance@company.com",
        },
      ];
      downloadFile("regulatory_sources_template.csv", rowsToCsv(sampleRows));
    });

    document.getElementById("reset-form-btn").addEventListener("click", () => {
      document.getElementById("intake-form").reset();
      container.innerHTML = "";
      container.appendChild(createSourceCard(0));
      refreshSourceCardLabels();
      document.getElementById("result-panel").hidden = true;
      window.scrollTo({ top: 0, behavior: "smooth" });
    });

    applyLang(currentLang);
  }

  document.addEventListener("DOMContentLoaded", init);
})();
