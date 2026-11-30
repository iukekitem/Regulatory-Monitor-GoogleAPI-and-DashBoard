# Brazil iGaming & iLottery Regulatory Radar

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-GitHub%20Pages-0284c7?style=for-the-badge&logo=githubpages&logoColor=white)](https://iukekitem.github.io/Regulatory-Monitor-GoogleAPI-and-DashBoard/)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-10b981?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Gemini AI](https://img.shields.io/badge/AI%20Filter-Gemini%203.8%20Flash-0369a1?style=for-the-badge&logo=googlegemini&logoColor=white)](https://ai.google.dev/)
[![GitHub Actions](https://img.shields.io/badge/Automation-GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)](https://github.com/features/actions)
[![Cost: $0/mo](https://img.shields.io/badge/Infrastructure-$0%20Serverless-059669?style=for-the-badge)](#architecture--design)

An automated, **zero-infrastructure, zero-false-positive** regulatory intelligence platform that monitors **19 Brazilian federal and state portals** for new iGaming, fixed-odds sports betting (*apostas de quota fixa*), iLottery, and **SIGAP** technical regulations every morning—delivering bilingual (EN/PT) AI-verified summaries to a live public web dashboard and zero-spam email alerts.

> **Live Dashboard:** [https://iukekitem.github.io/Regulatory-Monitor-GoogleAPI-and-DashBoard/](https://iukekitem.github.io/Regulatory-Monitor-GoogleAPI-and-DashBoard/)

---

## The Problem

Compliance and legal teams operating in Brazil's rapidly evolving betting and lottery market face a daily operational bottleneck:

1. **Fragmented Regulatory Landscape:** Binding rules (*Portarias*, *Instruções Normativas*, *Resoluções*, *Editais de Credenciamento*) and technical API changes (**SIGAP / SERPRO**) are scattered across federal portals and more than a dozen independent state lottery and regulatory agencies.
2. **Noisy Legacy Diff Tools:** Standard webpage-change monitors trigger constant false positives on footer timestamps, session tokens, cookie banners, layout tweaks, or unrelated announcements (e.g., water, sanitation, and highway notices published on multi-sector state agency websites like ARSP, AGRESE, SEFAZ-RN, and Parcerias SP).
3. **Zero-IT / Zero-Budget Constraints:** Standing up corporate cloud servers, databases, or firewall exceptions often requires lengthy IT approval cycles.

### The Solution

**Regulatory Radar** eliminates manual checking completely using a **$0/month serverless architecture** (GitHub Actions + GitHub Pages + Gemini API free tier + Google News RSS) paired with a **3-layer anti-false-positive verification pipeline** and an **automatic Google News RSS + Gemini AI fallback** for geo-restricted `.gov.br` portals.

---

## Live Dashboard Preview

### 1. Executive Overview & Verified Updates Feed
Displays real-time KPIs (**Verified Updates**, **Sources Healthy**, **False Positives Blocked**, **Last Automated Run** in BRT, and **Est. Time Saved**), interactive filters by jurisdiction/level/impact, and an instant **EN / PT** summary toggle.

The **Est. Time Saved** KPI dynamically tracks cumulative human compliance time saved across 7-day-a-week automated runs: `3 min × sources_checked` (~57 min per full 19-source run) **plus** `10 min × verified_updates` whenever new regulations are detected, summarized bilingually, and emailed.

![Dashboard Overview and Verified Updates](assets/dashboard-overview.png)

### 2. Monitored Sources Health Matrix (19 Federal & State Portals)
Tracks the live operational status of every configured source, including HTTP status, tracked document count, last checked timestamp (BRT), direct links, and transparent warnings when a portal falls back to AI public search.

![Monitored Sources Health Matrix](assets/dashboard-sources.png)

### 3. Automated Run Audit Log
Maintains an auditable history of every daily execution, showing exactly how many sources were checked, how many raw candidates were detected, how many false positives were blocked by the AI gate, and how many verified updates were published.

![Automated Run Audit Log](assets/dashboard-runs.png)

---

## Architecture & Design

```mermaid
flowchart TD
    Cron["GitHub Actions Cron<br/>Daily 08:00 BRT (11:00 UTC)"] --> Runner["Python Monitoring Engine<br/>(monitor/cli.py)"]

    Runner --> Fetcher["Resilient HTTP Fetcher<br/>(httpx + .gov.br SSL fallback)"]
    Fetcher -->|HTTP 200 OK| Extractor["Layer 1: Targeted HTML Extractor<br/>(Strip nav/footer/UTM, extract Doc IDs & section hashes)"]
    Fetcher -->|HTTP 403 / Timeout| Fallback["Automatic Sanctioned Fallback<br/>(Google News RSS + Gemini AI Filter)"]

    Extractor --> Diff["Layer 2: State Diff & Dedup<br/>(Compare against docs/data/state.json)"]
    Diff -->|Unchanged| Silent["Drop Silently (0 Noise)"]
    Diff -->|New / Changed Candidates| Gate["Layer 3: Gemini 3.8 Flash Semantic Gate<br/>(Structured JSON Schema · Confidence >= 0.75)"]

    Gate -->|Irrelevant / Non-iGaming Sector| Silent
    Gate -->|Verified Regulation| Store["Persist to docs/data/*.json<br/>(state.json, updates.json, runs.json)"]
    Fallback -->|Verified Regulation| Store

    Store --> Pages["GitHub Pages Static Dashboard<br/>(Zero Backend · Auto-Updated)"]
    Store --> Email["Zero-Spam SMTP Email Digest<br/>(Fires ONLY when verified_updates > 0)"]
```

### How False Positives Are Eliminated (3-Layer Gate)

| Layer | Component | What It Blocks |
| :--- | :--- | :--- |
| **Layer 1: Targeted Extraction** | `monitor/extractor.py` | Strips `<nav>`, `<header>`, `<footer>`, scripts, cookie/LGPD banners, pagination, and volatile tracking query params (`utm_*`, `ts`, `sessionid`). Extracts structured regulatory links (`Portaria`, `Instrução Normativa`, `Resolução`, `Decreto`, `Edital`) and heading-level section hashes for SIGAP technical documentation. |
| **Layer 2: State Deduplication & RSS Auto-Baseline** | `monitor/state.py` | Persists canonical URLs, section content hashes, and `web_search_seen` RSS keys in `docs/data/state.json`. Auto-baselines existing RSS items on first run and pre-deduplicates before calling Gemini so already-seen notices consume **0 API calls**. |
| **Layer 2.5: Multi-Sector Keyword Pre-Filter** | `monitor/ai_filter.py` | Deterministically filters obvious non-betting/non-lottery notices on multi-sector state portals (ARSP, AGRESE, SEFAZ-RN, Parcerias SP, Tocantins Parcerias) before invoking Gemini, keeping daily usage well within the Free Tier 20 RPD limit. |
| **Layer 3: Gemini Semantic Gate** | `monitor/ai_filter.py` | Passes only genuinely new gaming/lottery candidates to `gemini-3.8-flash` (`thinking_budget=0` for fast ~1–2s classification) using strict Pydantic JSON schemas (`CandidateVerdictBatch`). Only items with `is_relevant = true` and `confidence >= 0.75` are published. |

### Handling Geo-Restricted `.gov.br` Portals Cleanly

Several Brazilian state `.gov.br` portals geo-restrict cloud runner IPs outside Brazil (returning `HTTP 403` or connection timeouts). Rather than spoofing headers or bypassing access controls, `monitor/cli.py` automatically falls back to **free Google News RSS feeds filtered by Gemini AI** for any unreachable agency, capturing recent *portarias*, *editais*, and resolutions—ensuring uninterrupted coverage at **$0/month** while staying 100% compliant.

### Zero-Spam Email Alerts

`monitor/notifier.py` builds a responsive HTML + plain-text compliance digest containing:
- Color-coded impact badges (**HIGH / MEDIUM / INFO**)
- Jurisdiction, agency, and official document number
- Bilingual (**English + Portuguese**) AI-generated compliance summaries
- Direct clickable links to the official source and the live dashboard

**Zero-spam guarantee:** Emails are suppressed completely on quiet days and fire **only** when `verified_updates > 0`.

---

## Monitored Jurisdictions (19 Sources)

All 19 sources are scanned daily at **08:00 BRT (11:00 UTC)**:

| Jurisdiction | Source / Agency | Type |
| :--- | :--- | :--- |
| **Federal** | Ministry of Finance (SPA/MF) — Apostas de Quota Fixa Portal | Portal |
| **Federal** | Ministry of Finance (SPA/MF) — Legislação Directory | Portal |
| **Federal** | SERPRO / SPA/MF — SIGAP API Specifications | Technical Docs (Section Diff) |
| **Federal** | SERPRO / SPA/MF — SIGAP Modelo de Dados | Technical Docs (Section Diff) |
| **Minas Gerais** | Loteria Mineira (LEMG) & Portal MG — LEMG | Portal + AI Fallback |
| **Paraná** | Lottopar — Atos Normativos & Portarias | Portal |
| **Rio de Janeiro** | LOTERJ — Portarias | Portal |
| **Tocantins** | Tocantins Parcerias & Lototins | Portal + AI Fallback |
| **Paraíba** | LOTEP — Legislação | Portal |
| **São Paulo** | Digital Platform for Partnerships (Governo de SP) | Portal |
| **Espírito Santo** | ARSP — Resoluções | Portal (Multi-sector AI Filtered) |
| **Maranhão** | Maranhão Parcerias / LOTEMA | Portal |
| **Sergipe** | AGRESE + Banese / CTLOTESE | Portal + Google News RSS + Gemini AI |
| **Rio Grande do Norte** | SEFAZ-RN | Portal + Google News RSS + Gemini AI |
| **Other Brazilian States** | Emerging State Lotteries & iGaming Regulations | Google News RSS + Gemini AI |

---

## Tech Stack

- **Core Engine:** Python 3.12+, `httpx`, `BeautifulSoup4`, `lxml`, `PyYAML`, `Pydantic v2`
- **AI Verification & RSS Sweeps:** Free public Google News RSS feeds + Google `google-genai` SDK (`gemini-3.8-flash` with structured JSON output and automatic retry on transient spikes)
- **Notifications:** Python standard-library `smtplib` + `email.message` (STARTTLS, Gmail App Password or any SMTP provider)
- **Frontend Dashboard:** Zero-build static HTML5, CSS3, and Vanilla ES6+ reading versioned JSON state directly from `docs/data/`
- **CI/CD & Hosting:** GitHub Actions (cron + `workflow_dispatch`) & GitHub Pages
- **Testing:** `pytest` (9 automated unit & integration tests covering extraction, deduplication, AI noise filtering, email suppression/delivery, and unreachable-portal search fallback)

---

## Project Structure

```text
.
├── .github/workflows/
│   └── daily-monitor.yml     # Daily 08:00 BRT cron + manual test_email / baseline triggers
├── assets/                   # Dashboard screenshots for documentation
├── docs/                     # GitHub Pages static web dashboard
│   ├── index.html            # Dashboard layout & tabs
│   ├── styles.css            # Light green & blue executive theme
│   ├── app.js                # Interactive filtering, EN/PT toggle & BRT formatting
│   └── data/                 # Versioned JSON state committed by Actions
│       ├── state.json        # Tracked item hashes & per-source health
│       ├── updates.json      # AI-verified regulatory updates feed
│       └── runs.json         # Execution audit log
├── monitor/                  # Python monitoring package
│   ├── cli.py                # CLI runner & orchestration
│   ├── fetcher.py            # Resilient HTTP client with .gov.br SSL fallback
│   ├── extractor.py          # Layer 1 HTML & docs section extractor
│   ├── state.py              # Layer 2 JSON diff & deduplication store
│   ├── ai_filter.py          # Layer 3 Gemini structured filter & Google News RSS verification
│   ├── notifier.py           # Zero-spam HTML/text SMTP email digest
│   └── models.py             # Pydantic data schemas
├── tests/
│   └── test_monitor.py       # Automated pytest suite
├── sources.yaml              # Declarative registry of all 19 monitored sources
└── requirements.txt
```

---

## Quickstart & Zero-IT Deployment

### 1. Deploy on GitHub (Free Cloud)
1. Fork or push this repository to GitHub (`main` branch).
2. In **Settings → Pages**, set **Deploy from a branch** → `main` → `/docs`.
3. In **Settings → Secrets and variables → Actions**, add:
   - `GEMINI_API_KEY` — Free API key from [Google AI Studio](https://aistudio.google.com/apikey)
   - `SMTP_USERNAME` — Sender email address (e.g., Gmail)
   - `SMTP_PASSWORD` — 16-character [Google App Password](https://myaccount.google.com/apppasswords)
   - `ALERT_EMAIL_TO` — Comma-separated recipient email(s)
   - `DASHBOARD_URL` *(optional)* — Your GitHub Pages URL
4. Open **Actions → Daily Regulatory Screen — All Sources → Run workflow** and toggle `test_email` to verify email delivery.

### 2. Run Locally & Run Tests

```bash
# Install dependencies
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Run automated test suite
.venv/bin/python -m pytest -v

# Snapshot baseline across all sources (no alerts emitted)
.venv/bin/python -m monitor --schedule all --baseline

# Run a live AI-filtered scan
export GEMINI_API_KEY="your-key"
.venv/bin/python -m monitor --schedule all

# Preview the dashboard locally
python3 -m http.server 8000 --directory docs
```

---

## Extending the Platform

To monitor a new regulator or state lottery, add a YAML block to [`sources.yaml`](sources.yaml) (no Python changes required):

```yaml
  - id: ba_loteba
    name: "LOTEBA — Bahia State Lottery"
    jurisdiction: "Bahia"
    agency: "LOTEBA"
    schedule: "weekly"
    type: "portal"
    url: "https://example.ba.gov.br/"
    content_selectors:
      - "main"
      - "article"
```

---

*Developed by Joao Victor*
