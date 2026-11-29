# Brazil iGaming & iLottery Regulatory Radar

Automated, zero-IT regulatory monitoring for Brazilian federal (SPA/MF, SIGAP) and state lottery / iGaming portals, powered by **GitHub Actions**, **Gemini AI** (3-layer anti-false-positive filter + Google Search grounding), and a live **GitHub Pages** web dashboard.

## Monitored Schedule

- **Daily All-Sources Screen (08:00 BRT / 11:00 UTC):**
  - **Federal:** SPA/MF Apostas de Quota Fixa Portal & Legislação Directory, SIGAP API Specifications & Modelo de Dados (SERPRO).
  - **States:** Minas Gerais (LEMG & Portal MG), Paraná (Lottopar Atos Normativos & Portarias), Rio de Janeiro (LOTERJ), Tocantins (Tocantins Parcerias & Lototins), Paraíba (LOTEP), São Paulo (Parcerias SP), Espírito Santo (ARSP), Maranhão (MAPA / LOTEMA), Sergipe (AGRESE + Banese/CTLOTESE AI search), Rio Grande do Norte (SEFAZ-RN), and an automated AI web search across other Brazilian states.
  - **Automatic Fallback:** If any state portal is geo-restricted or times out from cloud runners, the monitor automatically falls back to **Gemini Google Search grounding** for that agency so updates are still captured without bypassing any site controls.
  - **Zero-Spam Email Alerts:** Emails are only sent when at least one genuine new regulatory update is verified.

## Zero-IT Cloud Setup (5 Minutes)

1. **Push to GitHub:**
   Create a new GitHub repository (public or private) and push this folder to the `main` branch.
2. **Add your Secrets (Gemini AI + Email Alerts):**
   In your GitHub repo, go to **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `GEMINI_API_KEY`: Free key from [Google AI Studio](https://aistudio.google.com/apikey).
   - `SMTP_USERNAME`: Your Gmail address (e.g. `yourname@gmail.com`).
   - `SMTP_PASSWORD`: A 16-character [Google App Password](https://myaccount.google.com/apppasswords) (requires 2-Step Verification on your Google account; works with zero IT involvement).
   - `ALERT_EMAIL_TO`: Recipient email(s), comma-separated (e.g. `you@company.com, teammate@company.com`).
   - *(Optional)* `DASHBOARD_URL`: Your GitHub Pages URL so every email includes a one-click button to the live dashboard.
   - *(Optional)* `SMTP_HOST` / `SMTP_PORT`: Defaults to `smtp.gmail.com` / `587`.
   > Emails are **only sent when genuine new regulatory updates are verified** (zero spam on quiet days).
3. **Enable the Web Dashboard (GitHub Pages):**
   - Go to **Settings → Pages**.
   - Under **Build and deployment**, select **Deploy from a branch**, choose **`main`** and folder **`/docs`**, then click **Save**.
   - Your dashboard will be live at `https://<your-username>.github.io/<repo-name>/`.
4. **Done!**
   - GitHub Actions runs automatically every day at 08:00 BRT (Federal) and every Tuesday at 09:00 BRT (States).
   - You can also trigger any run manually from the **Actions** tab.

## How False Positives Are Eliminated

1. **Targeted Extraction:** Strips navigation, footers, scripts, cookie banners, and session/UTM parameters; extracts only structured regulatory links and documentation sections.
2. **State Deduplication:** Tracks every seen URL and section hash in `docs/data/state.json` so layout changes never re-trigger.
3. **Gemini Semantic Gate:** Newly detected items are evaluated by Gemini (`gemini-2.5-flash`) with strict instructions to reject non-regulatory pages and unrelated government sectors (such as sanitation, roads, or energy on multi-sector agency portals like ARSP, AGRESE, SEFAZ-RN, or Parcerias SP). Only high-confidence (`>= 0.75`) regulatory updates appear on the dashboard.

## Local Usage

```bash
# Run a baseline snapshot (indexes current links without alerting)
.venv/bin/python -m monitor --schedule all --baseline

# Run a live check (requires GEMINI_API_KEY)
export GEMINI_API_KEY="your-key"
.venv/bin/python -m monitor --schedule daily

# Preview the dashboard locally
python3 -m http.server 8000 --directory docs
# Open http://localhost:8000
```

To add or edit monitored portals, update `sources.yaml`.
